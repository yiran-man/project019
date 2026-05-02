import streamlit as st
import pandas as pd
from datetime import datetime
from sqlalchemy import or_
from config import SessionLocal
from models import House, Owner

# 设置页面配置
st.set_page_config(page_title="房屋信息管理 - 物业小区房屋管理系统", page_icon="🏢", layout="wide")

# 初始化数据库会话
def get_db():
    if 'db' not in st.session_state:
        st.session_state.db = SessionLocal()
    return st.session_state.db

# 检查登录状态
def check_login():
    if 'logged_in' not in st.session_state or not st.session_state.logged_in:
        st.warning("请先登录")
        st.stop()

check_login()

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>🏢 房屋信息管理</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()

# 侧边栏操作选项
st.sidebar.markdown("### 📋 操作选项")
operation = st.sidebar.radio(
    "选择操作",
    ["查看房屋列表", "添加房屋", "编辑房屋", "删除房屋"],
    index=0
)

# 根据操作显示不同内容
if operation == "查看房屋列表":
    # 搜索和筛选
    st.subheader("🔍 搜索和筛选")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        search_keyword = st.text_input("搜索（楼栋/单元/房号）", placeholder="请输入关键词")
    with col2:
        status_filter = st.selectbox(
            "状态筛选",
            ["全部", "空置", "已入住", "已出租"],
            index=0
        )
    with col3:
        building_filter = st.selectbox(
            "楼栋筛选",
            ["全部"] + [h.building for h in db.query(House.building).distinct().all()]
        )
    
    # 构建查询
    query = db.query(House)
    
    if search_keyword:
        query = query.filter(
            or_(
                House.building.contains(search_keyword),
                House.unit.contains(search_keyword),
                House.room_number.contains(search_keyword)
            )
        )
    
    if status_filter != "全部":
        query = query.filter(House.status == status_filter)
    
    if building_filter != "全部":
        query = query.filter(House.building == building_filter)
    
    # 执行查询
    houses = query.all()
    
    # 显示房屋列表
    if houses:
        st.subheader("📋 房屋列表")
        
        # 准备数据
        house_data = []
        for house in houses:
            # 获取业主信息
            owners = db.query(Owner).filter(Owner.house_id == house.id, Owner.is_active == True).all()
            owner_names = "、".join([o.name for o in owners]) if owners else "无"
            
            house_data.append({
                'ID': house.id,
                '楼栋': house.building,
                '单元': house.unit,
                '房号': house.room_number,
                '楼层': house.floor,
                '户型': house.house_type,
                '面积(㎡)': house.area,
                '状态': house.status,
                '业主': owner_names
            })
        
        house_df = pd.DataFrame(house_data)
        
        # 使用 st.dataframe 显示数据
        st.dataframe(
            house_df,
            column_config={
                'ID': st.column_config.NumberColumn('ID', width='small'),
                '楼栋': st.column_config.TextColumn('楼栋', width='small'),
                '单元': st.column_config.TextColumn('单元', width='small'),
                '房号': st.column_config.TextColumn('房号', width='small'),
                '楼层': st.column_config.NumberColumn('楼层', width='small'),
                '户型': st.column_config.TextColumn('户型', width='small'),
                '面积(㎡)': st.column_config.NumberColumn('面积(㎡)', width='small'),
                '状态': st.column_config.SelectboxColumn(
                    '状态',
                    options=['空置', '已入住', '已出租'],
                    width='small'
                ),
                '业主': st.column_config.TextColumn('业主', width='medium')
            },
            use_container_width=True,
            hide_index=True
        )
        
        # 显示统计信息
        st.markdown("---")
        st.subheader("📊 统计信息")
        
        total_count = len(houses)
        occupied_count = len([h for h in houses if h.status == '已入住'])
        vacant_count = len([h for h in houses if h.status == '空置'])
        rented_count = len([h for h in houses if h.status == '已出租'])
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("房屋总数", total_count)
        with col2:
            st.metric("已入住", occupied_count, f"{(occupied_count/total_count*100):.1f}%" if total_count > 0 else "0%")
        with col3:
            st.metric("空置", vacant_count, f"{(vacant_count/total_count*100):.1f}%" if total_count > 0 else "0%")
        with col4:
            st.metric("已出租", rented_count, f"{(rented_count/total_count*100):.1f}%" if total_count > 0 else "0%")
    else:
        st.info("暂无符合条件的房屋记录")

elif operation == "添加房屋":
    st.subheader("➕ 添加新房屋")
    
    with st.form("add_house_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            building = st.text_input("楼栋 *", placeholder="例如：1栋")
            unit = st.text_input("单元 *", placeholder="例如：1单元")
            room_number = st.text_input("房号 *", placeholder="例如：101")
            floor = st.number_input("楼层", min_value=1, max_value=50, value=1)
        
        with col2:
            area = st.number_input("面积(㎡) *", min_value=0.0, value=80.0, step=0.1)
            house_type = st.selectbox("户型", ["一室一厅", "两室一厅", "三室一厅", "三室两厅", "四室两厅"])
            status = st.selectbox("状态", ["空置", "已入住", "已出租"])
        
        submit_button = st.form_submit_button("添加房屋", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not building or not unit or not room_number or not area:
                st.error("请填写所有必填字段（带 * 的字段）")
            else:
                # 检查是否已存在相同的房屋
                existing_house = db.query(House).filter(
                    House.building == building,
                    House.unit == unit,
                    House.room_number == room_number
                ).first()
                
                if existing_house:
                    st.error(f"该房屋已存在：{building}{unit}{room_number}")
                else:
                    # 创建新房屋
                    new_house = House(
                        building=building,
                        unit=unit,
                        room_number=room_number,
                        floor=floor,
                        area=area,
                        house_type=house_type,
                        status=status
                    )
                    
                    try:
                        db.add(new_house)
                        db.commit()
                        st.success(f"房屋添加成功：{building}{unit}{room_number}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"添加失败：{e}")

elif operation == "编辑房屋":
    st.subheader("✏️ 编辑房屋信息")
    
    # 选择要编辑的房屋
    all_houses = db.query(House).all()
    
    if all_houses:
        # 创建房屋选择列表
        house_options = [
            f"{h.id} - {h.building}{h.unit}{h.room_number} ({h.status})" 
            for h in all_houses
        ]
        
        selected_house_option = st.selectbox(
            "选择要编辑的房屋",
            house_options,
            index=0
        )
        
        # 解析选择的房屋ID
        selected_house_id = int(selected_house_option.split(" - ")[0])
        selected_house = db.query(House).filter(House.id == selected_house_id).first()
        
        if selected_house:
            with st.form("edit_house_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    building = st.text_input("楼栋 *", value=selected_house.building, placeholder="例如：1栋")
                    unit = st.text_input("单元 *", value=selected_house.unit, placeholder="例如：1单元")
                    room_number = st.text_input("房号 *", value=selected_house.room_number, placeholder="例如：101")
                    floor = st.number_input("楼层", min_value=1, max_value=50, value=selected_house.floor or 1)
                
                with col2:
                    area = st.number_input("面积(㎡) *", min_value=0.0, value=selected_house.area, step=0.1)
                    house_type = st.selectbox(
                        "户型",
                        ["一室一厅", "两室一厅", "三室一厅", "三室两厅", "四室两厅"],
                        index=["一室一厅", "两室一厅", "三室一厅", "三室两厅", "四室两厅"].index(selected_house.house_type) if selected_house.house_type else 0
                    )
                    status = st.selectbox(
                        "状态",
                        ["空置", "已入住", "已出租"],
                        index=["空置", "已入住", "已出租"].index(selected_house.status) if selected_house.status else 0
                    )
                
                submit_button = st.form_submit_button("保存修改", use_container_width=True)
                
                if submit_button:
                    # 验证必填字段
                    if not building or not unit or not room_number or not area:
                        st.error("请填写所有必填字段（带 * 的字段）")
                    else:
                        # 检查是否已存在相同的房屋（排除当前房屋）
                        existing_house = db.query(House).filter(
                            House.building == building,
                            House.unit == unit,
                            House.room_number == room_number,
                            House.id != selected_house_id
                        ).first()
                        
                        if existing_house:
                            st.error(f"该房屋已存在：{building}{unit}{room_number}")
                        else:
                            # 更新房屋信息
                            selected_house.building = building
                            selected_house.unit = unit
                            selected_house.room_number = room_number
                            selected_house.floor = floor
                            selected_house.area = area
                            selected_house.house_type = house_type
                            selected_house.status = status
                            selected_house.updated_at = datetime.now()
                            
                            try:
                                db.commit()
                                st.success(f"房屋信息更新成功：{building}{unit}{room_number}")
                            except Exception as e:
                                db.rollback()
                                st.error(f"更新失败：{e}")
    else:
        st.info("暂无房屋记录可编辑")

elif operation == "删除房屋":
    st.subheader("🗑️ 删除房屋")
    st.warning("⚠️ 删除操作不可恢复，请谨慎操作！")
    
    # 选择要删除的房屋
    all_houses = db.query(House).all()
    
    if all_houses:
        # 创建房屋选择列表
        house_options = [
            f"{h.id} - {h.building}{h.unit}{h.room_number} ({h.status})" 
            for h in all_houses
        ]
        
        selected_house_option = st.selectbox(
            "选择要删除的房屋",
            house_options,
            index=0
        )
        
        # 解析选择的房屋ID
        selected_house_id = int(selected_house_option.split(" - ")[0])
        selected_house = db.query(House).filter(House.id == selected_house_id).first()
        
        if selected_house:
            # 显示房屋信息
            st.markdown("### 房屋信息")
            st.write(f"**楼栋：** {selected_house.building}")
            st.write(f"**单元：** {selected_house.unit}")
            st.write(f"**房号：** {selected_house.room_number}")
            st.write(f"**面积：** {selected_house.area} ㎡")
            st.write(f"**状态：** {selected_house.status}")
            
            # 检查是否有关联数据
            related_owners = db.query(Owner).filter(Owner.house_id == selected_house.id).count()
            
            if related_owners > 0:
                st.warning(f"⚠️ 该房屋关联了 {related_owners} 个业主信息，删除前请先处理关联数据")
            
            # 确认删除
            confirm_delete = st.checkbox("我确认要删除该房屋及其所有关联数据")
            
            if st.button("删除房屋", use_container_width=True, type="primary"):
                if not confirm_delete:
                    st.error("请先确认删除操作")
                else:
                    try:
                        # 先删除关联的业主
                        db.query(Owner).filter(Owner.house_id == selected_house.id).delete()
                        
                        # 删除房屋
                        db.delete(selected_house)
                        db.commit()
                        
                        st.success(f"房屋删除成功：{selected_house.building}{selected_house.unit}{selected_house.room_number}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"删除失败：{e}")
    else:
        st.info("暂无房屋记录可删除")
