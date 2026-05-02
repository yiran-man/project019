import streamlit as st
import pandas as pd
from datetime import datetime
from sqlalchemy import or_
from config import SessionLocal
from models import Owner, House

# 设置页面配置
st.set_page_config(page_title="业主信息管理 - 物业小区房屋管理系统", page_icon="👤", layout="wide")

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

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>👤 业主信息管理</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()

# 侧边栏操作选项
st.sidebar.markdown("### 📋 操作选项")
operation = st.sidebar.radio(
    "选择操作",
    ["查看业主列表", "添加业主", "编辑业主", "删除业主"],
    index=0
)

# 根据操作显示不同内容
if operation == "查看业主列表":
    # 搜索和筛选
    st.subheader("🔍 搜索和筛选")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        search_keyword = st.text_input("搜索（姓名/电话/房号）", placeholder="请输入关键词")
    with col2:
        owner_type_filter = st.selectbox(
            "业主类型",
            ["全部", "业主", "租户"],
            index=0
        )
    with col3:
        status_filter = st.selectbox(
            "状态",
            ["全部", "活跃", "非活跃"],
            index=0
        )
    
    # 构建查询
    query = db.query(Owner)
    
    if search_keyword:
        # 关联房屋表进行查询
        query = query.join(House, Owner.house_id == House.id).filter(
            or_(
                Owner.name.contains(search_keyword),
                Owner.phone.contains(search_keyword),
                House.building.contains(search_keyword),
                House.unit.contains(search_keyword),
                House.room_number.contains(search_keyword)
            )
        )
    
    if owner_type_filter != "全部":
        query = query.filter(Owner.owner_type == owner_type_filter)
    
    if status_filter == "活跃":
        query = query.filter(Owner.is_active == True)
    elif status_filter == "非活跃":
        query = query.filter(Owner.is_active == False)
    
    # 执行查询
    owners = query.all()
    
    # 显示业主列表
    if owners:
        st.subheader("📋 业主列表")
        
        # 准备数据
        owner_data = []
        for owner in owners:
            # 获取房屋信息
            house = db.query(House).filter(House.id == owner.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            
            owner_data.append({
                'ID': owner.id,
                '姓名': owner.name,
                '电话': owner.phone,
                '身份证号': owner.id_card or '未填写',
                '房号': house_info,
                '业主类型': owner.owner_type,
                '入住时间': owner.move_in_date.strftime('%Y-%m-%d') if owner.move_in_date else '未填写',
                '主要联系人': '是' if owner.is_primary else '否',
                '状态': '活跃' if owner.is_active else '非活跃'
            })
        
        owner_df = pd.DataFrame(owner_data)
        
        # 使用 st.dataframe 显示数据
        st.dataframe(
            owner_df,
            column_config={
                'ID': st.column_config.NumberColumn('ID', width='small'),
                '姓名': st.column_config.TextColumn('姓名', width='small'),
                '电话': st.column_config.TextColumn('电话', width='medium'),
                '身份证号': st.column_config.TextColumn('身份证号', width='medium'),
                '房号': st.column_config.TextColumn('房号', width='small'),
                '业主类型': st.column_config.SelectboxColumn(
                    '业主类型',
                    options=['业主', '租户'],
                    width='small'
                ),
                '入住时间': st.column_config.TextColumn('入住时间', width='small'),
                '主要联系人': st.column_config.TextColumn('主要联系人', width='small'),
                '状态': st.column_config.SelectboxColumn(
                    '状态',
                    options=['活跃', '非活跃'],
                    width='small'
                )
            },
            use_container_width=True,
            hide_index=True
        )
        
        # 显示统计信息
        st.markdown("---")
        st.subheader("📊 统计信息")
        
        total_count = len(owners)
        owner_count = len([o for o in owners if o.owner_type == '业主'])
        tenant_count = len([o for o in owners if o.owner_type == '租户'])
        active_count = len([o for o in owners if o.is_active])
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("业主总数", total_count)
        with col2:
            st.metric("业主", owner_count, f"{(owner_count/total_count*100):.1f}%" if total_count > 0 else "0%")
        with col3:
            st.metric("租户", tenant_count, f"{(tenant_count/total_count*100):.1f}%" if total_count > 0 else "0%")
        with col4:
            st.metric("活跃", active_count, f"{(active_count/total_count*100):.1f}%" if total_count > 0 else "0%")
    else:
        st.info("暂无符合条件的业主记录")

elif operation == "添加业主":
    st.subheader("➕ 添加新业主")
    
    with st.form("add_owner_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            # 选择房屋
            all_houses = db.query(House).all()
            house_options = [
                f"{h.id} - {h.building}{h.unit}{h.room_number} ({h.status})" 
                for h in all_houses
            ]
            selected_house = st.selectbox(
                "选择房屋 *",
                house_options,
                index=0 if house_options else None
            )
            
            name = st.text_input("姓名 *", placeholder="请输入姓名")
            phone = st.text_input("联系电话 *", placeholder="请输入联系电话")
            id_card = st.text_input("身份证号", placeholder="请输入身份证号（选填）")
        
        with col2:
            owner_type = st.selectbox("业主类型", ["业主", "租户"])
            move_in_date = st.date_input("入住时间", value=datetime.now())
            is_primary = st.checkbox("是否为主要联系人", value=True)
            is_active = st.checkbox("是否活跃", value=True)
        
        submit_button = st.form_submit_button("添加业主", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not selected_house or not name or not phone:
                st.error("请填写所有必填字段（带 * 的字段）")
            else:
                # 解析房屋ID
                house_id = int(selected_house.split(" - ")[0])
                
                # 创建新业主
                new_owner = Owner(
                    house_id=house_id,
                    name=name,
                    phone=phone,
                    id_card=id_card,
                    move_in_date=datetime.combine(move_in_date, datetime.min.time()),
                    owner_type=owner_type,
                    is_primary=is_primary,
                    is_active=is_active
                )
                
                try:
                    db.add(new_owner)
                    db.commit()
                    st.success(f"业主添加成功：{name}")
                except Exception as e:
                    db.rollback()
                    st.error(f"添加失败：{e}")

elif operation == "编辑业主":
    st.subheader("✏️ 编辑业主信息")
    
    # 选择要编辑的业主
    all_owners = db.query(Owner).all()
    
    if all_owners:
        # 创建业主选择列表
        owner_options = [
            f"{o.id} - {o.name} ({o.phone})" 
            for o in all_owners
        ]
        
        selected_owner_option = st.selectbox(
            "选择要编辑的业主",
            owner_options,
            index=0
        )
        
        # 解析选择的业主ID
        selected_owner_id = int(selected_owner_option.split(" - ")[0])
        selected_owner = db.query(Owner).filter(Owner.id == selected_owner_id).first()
        
        if selected_owner:
            with st.form("edit_owner_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    # 选择房屋
                    all_houses = db.query(House).all()
                    house_options = [
                        f"{h.id} - {h.building}{h.unit}{h.room_number} ({h.status})" 
                        for h in all_houses
                    ]
                    
                    # 找到当前房屋的索引
                    current_house_index = 0
                    for i, option in enumerate(house_options):
                        if option.startswith(f"{selected_owner.house_id} - "):
                            current_house_index = i
                            break
                    
                    selected_house = st.selectbox(
                        "选择房屋 *",
                        house_options,
                        index=current_house_index
                    )
                    
                    name = st.text_input("姓名 *", value=selected_owner.name, placeholder="请输入姓名")
                    phone = st.text_input("联系电话 *", value=selected_owner.phone, placeholder="请输入联系电话")
                    id_card = st.text_input("身份证号", value=selected_owner.id_card or "", placeholder="请输入身份证号（选填）")
                
                with col2:
                    owner_type = st.selectbox(
                        "业主类型",
                        ["业主", "租户"],
                        index=["业主", "租户"].index(selected_owner.owner_type) if selected_owner.owner_type else 0
                    )
                    
                    move_in_date_value = selected_owner.move_in_date.date() if selected_owner.move_in_date else datetime.now().date()
                    move_in_date = st.date_input("入住时间", value=move_in_date_value)
                    
                    is_primary = st.checkbox("是否为主要联系人", value=selected_owner.is_primary)
                    is_active = st.checkbox("是否活跃", value=selected_owner.is_active)
                
                submit_button = st.form_submit_button("保存修改", use_container_width=True)
                
                if submit_button:
                    # 验证必填字段
                    if not selected_house or not name or not phone:
                        st.error("请填写所有必填字段（带 * 的字段）")
                    else:
                        # 解析房屋ID
                        house_id = int(selected_house.split(" - ")[0])
                        
                        # 更新业主信息
                        selected_owner.house_id = house_id
                        selected_owner.name = name
                        selected_owner.phone = phone
                        selected_owner.id_card = id_card
                        selected_owner.move_in_date = datetime.combine(move_in_date, datetime.min.time())
                        selected_owner.owner_type = owner_type
                        selected_owner.is_primary = is_primary
                        selected_owner.is_active = is_active
                        selected_owner.updated_at = datetime.now()
                        
                        try:
                            db.commit()
                            st.success(f"业主信息更新成功：{name}")
                        except Exception as e:
                            db.rollback()
                            st.error(f"更新失败：{e}")
    else:
        st.info("暂无业主记录可编辑")

elif operation == "删除业主":
    st.subheader("🗑️ 删除业主")
    st.warning("⚠️ 删除操作不可恢复，请谨慎操作！")
    
    # 选择要删除的业主
    all_owners = db.query(Owner).all()
    
    if all_owners:
        # 创建业主选择列表
        owner_options = [
            f"{o.id} - {o.name} ({o.phone})" 
            for o in all_owners
        ]
        
        selected_owner_option = st.selectbox(
            "选择要删除的业主",
            owner_options,
            index=0
        )
        
        # 解析选择的业主ID
        selected_owner_id = int(selected_owner_option.split(" - ")[0])
        selected_owner = db.query(Owner).filter(Owner.id == selected_owner_id).first()
        
        if selected_owner:
            # 获取房屋信息
            house = db.query(House).filter(House.id == selected_owner.house_id).first()
            
            # 显示业主信息
            st.markdown("### 业主信息")
            st.write(f"**姓名：** {selected_owner.name}")
            st.write(f"**电话：** {selected_owner.phone}")
            st.write(f"**身份证号：** {selected_owner.id_card or '未填写'}")
            st.write(f"**房号：** {house.building}{house.unit}{house.room_number}")
            st.write(f"**业主类型：** {selected_owner.owner_type}")
            st.write(f"**入住时间：** {selected_owner.move_in_date.strftime('%Y-%m-%d') if selected_owner.move_in_date else '未填写'}")
            
            # 确认删除
            confirm_delete = st.checkbox("我确认要删除该业主信息")
            
            if st.button("删除业主", use_container_width=True, type="primary"):
                if not confirm_delete:
                    st.error("请先确认删除操作")
                else:
                    try:
                        # 删除业主
                        db.delete(selected_owner)
                        db.commit()
                        
                        st.success(f"业主删除成功：{selected_owner.name}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"删除失败：{e}")
    else:
        st.info("暂无业主记录可删除")
