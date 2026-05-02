import streamlit as st
import pandas as pd
from datetime import datetime, date
from sqlalchemy import or_
from config import SessionLocal
from models import ParkingSpace, House

# 设置页面配置
st.set_page_config(page_title="车位信息管理 - 物业小区房屋管理系统", page_icon="🚗", layout="wide")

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

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>🚗 车位信息管理</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()

# 侧边栏操作选项
st.sidebar.markdown("### 📋 操作选项")
operation = st.sidebar.radio(
    "选择操作",
    ["查看车位列表", "添加车位", "编辑车位", "删除车位", "分配/收回车位"],
    index=0
)

# 根据操作显示不同内容
if operation == "查看车位列表":
    # 搜索和筛选
    st.subheader("🔍 搜索和筛选")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        search_keyword = st.text_input("搜索（车位编号/位置/车主）", placeholder="请输入关键词")
    with col2:
        status_filter = st.selectbox(
            "状态筛选",
            ["全部", "空置", "已使用", "已出售", "已出租"],
            index=0
        )
    with col3:
        type_filter = st.selectbox(
            "车位类型",
            ["全部", "标准车位", "小型车位", "大型车位"],
            index=0
        )
    
    # 构建查询
    query = db.query(ParkingSpace)
    
    if search_keyword:
        query = query.filter(
            or_(
                ParkingSpace.space_number.contains(search_keyword),
                ParkingSpace.location.contains(search_keyword),
                ParkingSpace.owner_name.contains(search_keyword),
                ParkingSpace.license_plate.contains(search_keyword)
            )
        )
    
    if status_filter != "全部":
        query = query.filter(ParkingSpace.status == status_filter)
    
    if type_filter != "全部":
        query = query.filter(ParkingSpace.space_type == type_filter)
    
    # 执行查询
    parking_spaces = query.order_by(ParkingSpace.space_number).all()
    
    # 显示车位列表
    if parking_spaces:
        st.subheader("📋 车位列表")
        
        # 准备数据
        parking_data = []
        for space in parking_spaces:
            # 获取关联的房屋信息
            house = None
            if space.house_id:
                house = db.query(House).filter(House.id == space.house_id).first()
            
            parking_data.append({
                'ID': space.id,
                '车位编号': space.space_number,
                '位置': space.location or '未填写',
                '类型': space.space_type,
                '状态': space.status,
                '车主姓名': space.owner_name or '无',
                '联系电话': space.owner_phone or '无',
                '车牌号': space.license_plate or '无',
                '月费(元)': space.monthly_fee,
                '关联房号': f"{house.building}{house.unit}{house.room_number}" if house else '无'
            })
        
        parking_df = pd.DataFrame(parking_data)
        
        # 使用 st.dataframe 显示数据
        st.dataframe(
            parking_df,
            column_config={
                'ID': st.column_config.NumberColumn('ID', width='small'),
                '车位编号': st.column_config.TextColumn('车位编号', width='small'),
                '位置': st.column_config.TextColumn('位置', width='medium'),
                '类型': st.column_config.SelectboxColumn(
                    '类型',
                    options=['标准车位', '小型车位', '大型车位'],
                    width='small'
                ),
                '状态': st.column_config.SelectboxColumn(
                    '状态',
                    options=['空置', '已使用', '已出售', '已出租'],
                    width='small'
                ),
                '车主姓名': st.column_config.TextColumn('车主姓名', width='small'),
                '联系电话': st.column_config.TextColumn('联系电话', width='medium'),
                '车牌号': st.column_config.TextColumn('车牌号', width='small'),
                '月费(元)': st.column_config.NumberColumn('月费(元)', width='small', format="%.2f"),
                '关联房号': st.column_config.TextColumn('关联房号', width='small')
            },
            use_container_width=True,
            hide_index=True
        )
        
        # 显示统计信息
        st.markdown("---")
        st.subheader("📊 统计信息")
        
        total_count = len(parking_spaces)
        vacant_count = len([s for s in parking_spaces if s.status == '空置'])
        used_count = len([s for s in parking_spaces if s.status == '已使用'])
        sold_count = len([s for s in parking_spaces if s.status == '已出售'])
        rented_count = len([s for s in parking_spaces if s.status == '已出租'])
        
        # 计算使用率
        usage_rate = ((total_count - vacant_count) / total_count * 100) if total_count > 0 else 0
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        with col1:
            st.metric("车位总数", total_count)
        with col2:
            st.metric("空置", vacant_count)
        with col3:
            st.metric("已使用", used_count)
        with col4:
            st.metric("已出售", sold_count)
        with col5:
            st.metric("已出租", rented_count)
        with col6:
            st.metric("使用率", f"{usage_rate:.1f}%")
    else:
        st.info("暂无符合条件的车位记录")

elif operation == "添加车位":
    st.subheader("➕ 添加新车位")
    
    with st.form("add_parking_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            space_number = st.text_input("车位编号 *", placeholder="例如：P001")
            location = st.text_input("车位位置", placeholder="例如：地下一层1区")
            space_type = st.selectbox("车位类型", ["标准车位", "小型车位", "大型车位"])
            monthly_fee = st.number_input("月费(元)", min_value=0.0, value=300.0, step=0.01)
        
        with col2:
            status = st.selectbox("状态", ["空置", "已使用", "已出售", "已出租"])
            
            # 只有状态不是空置时才显示车主信息
            owner_name = None
            owner_phone = None
            license_plate = None
            house_id = None
            start_date = None
            
            if status != "空置":
                # 选择关联的房屋
                all_houses = db.query(House).all()
                house_options = ["无"] + [
                    f"{h.id} - {h.building}{h.unit}{h.room_number}" 
                    for h in all_houses
                ]
                selected_house = st.selectbox(
                    "关联房屋",
                    house_options,
                    index=0
                )
                
                owner_name = st.text_input("车主姓名", placeholder="请输入车主姓名")
                owner_phone = st.text_input("联系电话", placeholder="请输入联系电话")
                license_plate = st.text_input("车牌号", placeholder="例如：京A12345")
                start_date = st.date_input("开始使用日期", value=date.today())
        
        remark = st.text_area("备注", placeholder="请输入备注信息（选填）")
        
        submit_button = st.form_submit_button("添加车位", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not space_number:
                st.error("请填写车位编号")
            else:
                # 检查是否已存在相同的车位编号
                existing_space = db.query(ParkingSpace).filter(
                    ParkingSpace.space_number == space_number
                ).first()
                
                if existing_space:
                    st.error(f"车位编号已存在：{space_number}")
                else:
                    # 解析房屋ID
                    house_id = None
                    if status != "空置" and selected_house != "无":
                        house_id = int(selected_house.split(" - ")[0])
                    
                    # 创建新车位
                    new_space = ParkingSpace(
                        space_number=space_number,
                        location=location,
                        space_type=space_type,
                        status=status,
                        house_id=house_id,
                        owner_name=owner_name,
                        owner_phone=owner_phone,
                        license_plate=license_plate,
                        monthly_fee=monthly_fee,
                        start_date=datetime.combine(start_date, datetime.min.time()) if start_date else None,
                        remark=remark
                    )
                    
                    try:
                        db.add(new_space)
                        db.commit()
                        st.success(f"车位添加成功：{space_number}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"添加失败：{e}")

elif operation == "编辑车位":
    st.subheader("✏️ 编辑车位信息")
    
    # 选择要编辑的车位
    all_spaces = db.query(ParkingSpace).order_by(ParkingSpace.space_number).all()
    
    if all_spaces:
        # 创建车位选择列表
        space_options = [
            f"{s.id} - {s.space_number} ({s.status})" 
            for s in all_spaces
        ]
        
        selected_space_option = st.selectbox(
            "选择要编辑的车位",
            space_options,
            index=0
        )
        
        # 解析选择的车位ID
        selected_space_id = int(selected_space_option.split(" - ")[0])
        selected_space = db.query(ParkingSpace).filter(ParkingSpace.id == selected_space_id).first()
        
        if selected_space:
            with st.form("edit_parking_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    space_number = st.text_input(
                        "车位编号 *",
                        value=selected_space.space_number,
                        placeholder="例如：P001"
                    )
                    location = st.text_input(
                        "车位位置",
                        value=selected_space.location or "",
                        placeholder="例如：地下一层1区"
                    )
                    
                    space_types = ["标准车位", "小型车位", "大型车位"]
                    current_type_index = space_types.index(selected_space.space_type) if selected_space.space_type in space_types else 0
                    space_type = st.selectbox(
                        "车位类型",
                        space_types,
                        index=current_type_index
                    )
                    
                    monthly_fee = st.number_input(
                        "月费(元)",
                        min_value=0.0,
                        value=selected_space.monthly_fee,
                        step=0.01
                    )
                
                with col2:
                    statuses = ["空置", "已使用", "已出售", "已出租"]
                    current_status_index = statuses.index(selected_space.status) if selected_space.status in statuses else 0
                    status = st.selectbox(
                        "状态",
                        statuses,
                        index=current_status_index
                    )
                    
                    # 选择关联的房屋
                    all_houses = db.query(House).all()
                    house_options = ["无"] + [
                        f"{h.id} - {h.building}{h.unit}{h.room_number}" 
                        for h in all_houses
                    ]
                    
                    # 找到当前房屋的索引
                    current_house_index = 0
                    if selected_space.house_id:
                        for i, option in enumerate(house_options):
                            if option.startswith(f"{selected_space.house_id} - "):
                                current_house_index = i
                                break
                    
                    selected_house = st.selectbox(
                        "关联房屋",
                        house_options,
                        index=current_house_index
                    )
                    
                    owner_name = st.text_input(
                        "车主姓名",
                        value=selected_space.owner_name or "",
                        placeholder="请输入车主姓名"
                    )
                    owner_phone = st.text_input(
                        "联系电话",
                        value=selected_space.owner_phone or "",
                        placeholder="请输入联系电话"
                    )
                    license_plate = st.text_input(
                        "车牌号",
                        value=selected_space.license_plate or "",
                        placeholder="例如：京A12345"
                    )
                
                start_date_value = selected_space.start_date.date() if selected_space.start_date else date.today()
                start_date = st.date_input("开始使用日期", value=start_date_value)
                
                remark = st.text_area(
                    "备注",
                    value=selected_space.remark or "",
                    placeholder="请输入备注信息（选填）"
                )
                
                submit_button = st.form_submit_button("保存修改", use_container_width=True)
                
                if submit_button:
                    # 验证必填字段
                    if not space_number:
                        st.error("请填写车位编号")
                    else:
                        # 检查是否已存在相同的车位编号（排除当前车位）
                        existing_space = db.query(ParkingSpace).filter(
                            ParkingSpace.space_number == space_number,
                            ParkingSpace.id != selected_space_id
                        ).first()
                        
                        if existing_space:
                            st.error(f"车位编号已存在：{space_number}")
                        else:
                            # 解析房屋ID
                            house_id = None
                            if selected_house != "无":
                                house_id = int(selected_house.split(" - ")[0])
                            
                            # 更新车位信息
                            selected_space.space_number = space_number
                            selected_space.location = location
                            selected_space.space_type = space_type
                            selected_space.status = status
                            selected_space.house_id = house_id
                            selected_space.owner_name = owner_name
                            selected_space.owner_phone = owner_phone
                            selected_space.license_plate = license_plate
                            selected_space.monthly_fee = monthly_fee
                            selected_space.start_date = datetime.combine(start_date, datetime.min.time())
                            selected_space.remark = remark
                            selected_space.updated_at = datetime.now()
                            
                            try:
                                db.commit()
                                st.success(f"车位信息更新成功：{space_number}")
                            except Exception as e:
                                db.rollback()
                                st.error(f"更新失败：{e}")
    else:
        st.info("暂无车位记录可编辑")

elif operation == "删除车位":
    st.subheader("🗑️ 删除车位")
    st.warning("⚠️ 删除操作不可恢复，请谨慎操作！")
    
    # 选择要删除的车位
    all_spaces = db.query(ParkingSpace).order_by(ParkingSpace.space_number).all()
    
    if all_spaces:
        # 创建车位选择列表
        space_options = [
            f"{s.id} - {s.space_number} ({s.status})" 
            for s in all_spaces
        ]
        
        selected_space_option = st.selectbox(
            "选择要删除的车位",
            space_options,
            index=0
        )
        
        # 解析选择的车位ID
        selected_space_id = int(selected_space_option.split(" - ")[0])
        selected_space = db.query(ParkingSpace).filter(ParkingSpace.id == selected_space_id).first()
        
        if selected_space:
            # 显示车位信息
            st.markdown("### 车位信息")
            st.write(f"**车位编号：** {selected_space.space_number}")
            st.write(f"**位置：** {selected_space.location or '未填写'}")
            st.write(f"**类型：** {selected_space.space_type}")
            st.write(f"**状态：** {selected_space.status}")
            st.write(f"**月费：** ¥{selected_space.monthly_fee:.2f}")
            
            if selected_space.status != "空置":
                st.write(f"**车主姓名：** {selected_space.owner_name or '无'}")
                st.write(f"**联系电话：** {selected_space.owner_phone or '无'}")
                st.write(f"**车牌号：** {selected_space.license_plate or '无'}")
                st.warning("⚠️ 该车位当前正在使用中，删除前请先收回车位")
            
            # 确认删除
            confirm_delete = st.checkbox("我确认要删除该车位")
            
            if st.button("删除车位", use_container_width=True, type="primary"):
                if not confirm_delete:
                    st.error("请先确认删除操作")
                else:
                    try:
                        # 删除车位
                        db.delete(selected_space)
                        db.commit()
                        
                        st.success(f"车位删除成功：{selected_space.space_number}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"删除失败：{e}")
    else:
        st.info("暂无车位记录可删除")

elif operation == "分配/收回车位":
    st.subheader("📦 分配/收回车位")
    
    # 选择操作类型
    operation_type = st.radio(
        "选择操作类型",
        ["分配车位", "收回车位"],
        index=0
    )
    
    if operation_type == "分配车位":
        # 只显示空置的车位
        vacant_spaces = db.query(ParkingSpace).filter(
            ParkingSpace.status == '空置'
        ).order_by(ParkingSpace.space_number).all()
        
        if vacant_spaces:
            # 创建车位选择列表
            space_options = [
                f"{s.id} - {s.space_number} ({s.space_type})" 
                for s in vacant_spaces
            ]
            
            selected_space_option = st.selectbox(
                "选择要分配的车位",
                space_options,
                index=0
            )
            
            # 解析选择的车位ID
            selected_space_id = int(selected_space_option.split(" - ")[0])
            selected_space = db.query(ParkingSpace).filter(ParkingSpace.id == selected_space_id).first()
            
            if selected_space:
                with st.form("assign_space_form"):
                    st.markdown(f"### 分配车位：{selected_space.space_number}")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # 选择关联的房屋
                        all_houses = db.query(House).all()
                        house_options = ["无"] + [
                            f"{h.id} - {h.building}{h.unit}{h.room_number}" 
                            for h in all_houses
                        ]
                        selected_house = st.selectbox(
                            "关联房屋",
                            house_options,
                            index=0
                        )
                        
                        owner_name = st.text_input("车主姓名 *", placeholder="请输入车主姓名")
                        owner_phone = st.text_input("联系电话 *", placeholder="请输入联系电话")
                    
                    with col2:
                        license_plate = st.text_input("车牌号", placeholder="例如：京A12345")
                        status = st.selectbox("分配状态", ["已使用", "已出租"])
                        start_date = st.date_input("开始使用日期", value=date.today())
                    
                    submit_button = st.form_submit_button("确认分配", use_container_width=True, type="primary")
                    
                    if submit_button:
                        if not owner_name or not owner_phone:
                            st.error("请填写车主姓名和联系电话")
                        else:
                            # 解析房屋ID
                            house_id = None
                            if selected_house != "无":
                                house_id = int(selected_house.split(" - ")[0])
                            
                            # 更新车位信息
                            selected_space.status = status
                            selected_space.house_id = house_id
                            selected_space.owner_name = owner_name
                            selected_space.owner_phone = owner_phone
                            selected_space.license_plate = license_plate
                            selected_space.start_date = datetime.combine(start_date, datetime.min.time())
                            selected_space.updated_at = datetime.now()
                            
                            try:
                                db.commit()
                                st.success(f"车位分配成功：{selected_space.space_number} -> {owner_name}")
                            except Exception as e:
                                db.rollback()
                                st.error(f"分配失败：{e}")
        else:
            st.info("暂无可分配的空置车位")
    
    elif operation_type == "收回车位":
        # 只显示已使用的车位
        used_spaces = db.query(ParkingSpace).filter(
            ParkingSpace.status.in_(['已使用', '已出租', '已出售'])
        ).order_by(ParkingSpace.space_number).all()
        
        if used_spaces:
            # 创建车位选择列表
            space_options = []
            for s in used_spaces:
                space_options.append(
                    f"{s.id} - {s.space_number} - {s.owner_name or '未知'} ({s.status})"
                )
            
            selected_space_option = st.selectbox(
                "选择要收回的车位",
                space_options,
                index=0
            )
            
            # 解析选择的车位ID
            selected_space_id = int(selected_space_option.split(" - ")[0])
            selected_space = db.query(ParkingSpace).filter(ParkingSpace.id == selected_space_id).first()
            
            if selected_space:
                # 显示车位信息
                st.markdown("### 车位信息")
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**车位编号：** {selected_space.space_number}")
                    st.write(f"**当前状态：** {selected_space.status}")
                    st.write(f"**车主姓名：** {selected_space.owner_name or '无'}")
                with col2:
                    st.write(f"**联系电话：** {selected_space.owner_phone or '无'}")
                    st.write(f"**车牌号：** {selected_space.license_plate or '无'}")
                    st.write(f"**开始使用日期：** {selected_space.start_date.strftime('%Y-%m-%d') if selected_space.start_date else '未知'}")
                
                # 收回原因
                end_date = st.date_input("收回日期", value=date.today())
                remark = st.text_area("收回备注", placeholder="请输入收回备注（选填）")
                
                # 确认收回
                confirm_reclaim = st.checkbox("我确认要收回该车位")
                
                if st.button("确认收回", use_container_width=True, type="primary"):
                    if not confirm_reclaim:
                        st.error("请先确认收回操作")
                    else:
                        # 更新车位信息
                        selected_space.status = "空置"
                        selected_space.house_id = None
                        selected_space.owner_name = None
                        selected_space.owner_phone = None
                        selected_space.license_plate = None
                        selected_space.end_date = datetime.combine(end_date, datetime.min.time())
                        selected_space.remark = remark
                        selected_space.updated_at = datetime.now()
                        
                        try:
                            db.commit()
                            st.success(f"车位收回成功：{selected_space.space_number}")
                        except Exception as e:
                            db.rollback()
                            st.error(f"收回失败：{e}")
        else:
            st.info("暂无可收回的车位")
