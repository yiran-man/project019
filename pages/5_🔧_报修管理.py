import streamlit as st
import pandas as pd
from datetime import datetime, date
from sqlalchemy import or_
from config import SessionLocal
from models import Repair, House, Owner, User

# 设置页面配置
st.set_page_config(page_title="报修管理 - 物业小区房屋管理系统", page_icon="🔧", layout="wide")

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

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>🔧 报修管理</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()
current_user = st.session_state.user

# 侧边栏操作选项
st.sidebar.markdown("### 📋 操作选项")
operation = st.sidebar.radio(
    "选择操作",
    ["查看报修列表", "录入报修", "处理报修", "编辑报修"],
    index=0
)

# 根据操作显示不同内容
if operation == "查看报修列表":
    # 搜索和筛选
    st.subheader("🔍 搜索和筛选")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        search_keyword = st.text_input("搜索（房号/报修人/类型）", placeholder="请输入关键词")
    with col2:
        status_filter = st.selectbox(
            "状态筛选",
            ["全部", "待处理", "处理中", "已完成"],
            index=0
        )
    with col3:
        urgency_filter = st.selectbox(
            "紧急程度",
            ["全部", "一般", "紧急", "非常紧急"],
            index=0
        )
    with col4:
        repair_type_filter = st.selectbox(
            "报修类型",
            ["全部", "水电维修", "管道疏通", "门窗维修", "家电维修", "其他"],
            index=0
        )
    
    # 日期范围筛选
    st.subheader("📅 日期范围筛选")
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("开始日期", value=date.today().replace(day=1))
    with col2:
        end_date = st.date_input("结束日期", value=date.today())
    
    # 构建查询
    query = db.query(Repair)
    
    if search_keyword:
        # 关联房屋表进行查询
        query = query.join(House, Repair.house_id == House.id).filter(
            or_(
                House.building.contains(search_keyword),
                House.unit.contains(search_keyword),
                House.room_number.contains(search_keyword),
                Repair.reporter_name.contains(search_keyword),
                Repair.reporter_phone.contains(search_keyword),
                Repair.repair_type.contains(search_keyword)
            )
        )
    
    if status_filter != "全部":
        query = query.filter(Repair.status == status_filter)
    
    if urgency_filter != "全部":
        query = query.filter(Repair.urgency == urgency_filter)
    
    if repair_type_filter != "全部":
        query = query.filter(Repair.repair_type == repair_type_filter)
    
    # 日期范围筛选
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())
    query = query.filter(Repair.repair_date.between(start_datetime, end_datetime))
    
    # 执行查询
    repairs = query.order_by(Repair.repair_date.desc()).all()
    
    # 显示报修列表
    if repairs:
        st.subheader("📋 报修列表")
        
        # 准备数据
        repair_data = []
        for repair in repairs:
            # 获取房屋信息
            house = db.query(House).filter(House.id == repair.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            
            # 获取分配的维修人员
            assigned_worker = None
            if repair.assigned_to:
                assigned_worker = db.query(User).filter(User.id == repair.assigned_to).first()
            
            repair_data.append({
                'ID': repair.id,
                '报修日期': repair.repair_date.strftime('%Y-%m-%d'),
                '房号': house_info,
                '报修人': repair.reporter_name,
                '联系电话': repair.reporter_phone,
                '报修类型': repair.repair_type,
                '紧急程度': repair.urgency,
                '状态': repair.status,
                '分配维修人员': assigned_worker.real_name if assigned_worker else '未分配',
                '处理费用': repair.cost
            })
        
        repair_df = pd.DataFrame(repair_data)
        
        # 使用 st.dataframe 显示数据
        st.dataframe(
            repair_df,
            column_config={
                'ID': st.column_config.NumberColumn('ID', width='small'),
                '报修日期': st.column_config.TextColumn('报修日期', width='small'),
                '房号': st.column_config.TextColumn('房号', width='small'),
                '报修人': st.column_config.TextColumn('报修人', width='small'),
                '联系电话': st.column_config.TextColumn('联系电话', width='medium'),
                '报修类型': st.column_config.SelectboxColumn(
                    '报修类型',
                    options=['水电维修', '管道疏通', '门窗维修', '家电维修', '其他'],
                    width='small'
                ),
                '紧急程度': st.column_config.SelectboxColumn(
                    '紧急程度',
                    options=['一般', '紧急', '非常紧急'],
                    width='small'
                ),
                '状态': st.column_config.SelectboxColumn(
                    '状态',
                    options=['待处理', '处理中', '已完成'],
                    width='small'
                ),
                '分配维修人员': st.column_config.TextColumn('分配维修人员', width='small'),
                '处理费用': st.column_config.NumberColumn('处理费用', width='small', format="%.2f")
            },
            use_container_width=True,
            hide_index=True
        )
        
        # 显示统计信息
        st.markdown("---")
        st.subheader("📊 统计信息")
        
        total_count = len(repairs)
        pending_count = len([r for r in repairs if r.status == '待处理'])
        processing_count = len([r for r in repairs if r.status == '处理中'])
        completed_count = len([r for r in repairs if r.status == '已完成'])
        
        # 计算费用
        total_cost = sum(r.cost for r in repairs)
        
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("总报修数", total_count)
        with col2:
            st.metric("待处理", pending_count)
        with col3:
            st.metric("处理中", processing_count)
        with col4:
            st.metric("已完成", completed_count)
        with col5:
            st.metric("总费用", f"¥{total_cost:.2f}")
    else:
        st.info("暂无符合条件的报修记录")

elif operation == "录入报修":
    st.subheader("➕ 录入报修信息")
    
    with st.form("add_repair_form"):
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
            
            # 报修人信息
            reporter_name = st.text_input("报修人 *", placeholder="请输入报修人姓名")
            reporter_phone = st.text_input("联系电话 *", placeholder="请输入联系电话")
            
            # 报修类型
            repair_type = st.selectbox(
                "报修类型 *",
                ["水电维修", "管道疏通", "门窗维修", "家电维修", "其他"]
            )
        
        with col2:
            # 报修日期
            repair_date = st.date_input("报修日期", value=date.today())
            
            # 紧急程度
            urgency = st.selectbox(
                "紧急程度",
                ["一般", "紧急", "非常紧急"]
            )
            
            # 问题描述
            description = st.text_area(
                "问题描述 *",
                placeholder="请详细描述报修问题",
                height=150
            )
        
        submit_button = st.form_submit_button("提交报修", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not selected_house or not reporter_name or not reporter_phone or not description:
                st.error("请填写所有必填字段（带 * 的字段）")
            else:
                # 解析房屋ID
                house_id = int(selected_house.split(" - ")[0])
                
                # 创建新报修记录
                new_repair = Repair(
                    house_id=house_id,
                    repair_date=datetime.combine(repair_date, datetime.min.time()),
                    reporter_name=reporter_name,
                    reporter_phone=reporter_phone,
                    repair_type=repair_type,
                    description=description,
                    urgency=urgency,
                    status="待处理",
                    created_by=current_user.id
                )
                
                try:
                    db.add(new_repair)
                    db.commit()
                    st.success(f"报修提交成功！报修ID：{new_repair.id}")
                except Exception as e:
                    db.rollback()
                    st.error(f"提交失败：{e}")

elif operation == "处理报修":
    st.subheader("🔧 处理报修")
    
    # 只显示待处理和处理中的报修
    pending_repairs = db.query(Repair).filter(
        or_(Repair.status == '待处理', Repair.status == '处理中')
    ).order_by(Repair.repair_date.desc()).all()
    
    if pending_repairs:
        # 创建报修选择列表
        repair_options = []
        for repair in pending_repairs:
            house = db.query(House).filter(House.id == repair.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            repair_options.append(
                f"{repair.id} - {house_info} - {repair.repair_type} - {repair.reporter_name} ({repair.status})"
            )
        
        selected_repair_option = st.selectbox(
            "选择要处理的报修",
            repair_options,
            index=0
        )
        
        # 解析选择的报修ID
        selected_repair_id = int(selected_repair_option.split(" - ")[0])
        selected_repair = db.query(Repair).filter(Repair.id == selected_repair_id).first()
        
        if selected_repair:
            # 获取房屋和业主信息
            house = db.query(House).filter(House.id == selected_repair.house_id).first()
            
            # 显示报修详情
            st.markdown("### 📋 报修详情")
            
            # 使用 expander 折叠详细信息
            with st.expander("查看详细信息"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**报修ID：** {selected_repair.id}")
                    st.write(f"**房号：** {house.building}{house.unit}{house.room_number}")
                    st.write(f"**报修人：** {selected_repair.reporter_name}")
                    st.write(f"**联系电话：** {selected_repair.reporter_phone}")
                with col2:
                    st.write(f"**报修日期：** {selected_repair.repair_date.strftime('%Y-%m-%d')}")
                    st.write(f"**报修类型：** {selected_repair.repair_type}")
                    st.write(f"**紧急程度：** {selected_repair.urgency}")
                    st.write(f"**当前状态：** {selected_repair.status}")
                
                st.write(f"**问题描述：** {selected_repair.description}")
                
                if selected_repair.assigned_to:
                    assigned_worker = db.query(User).filter(User.id == selected_repair.assigned_to).first()
                    st.write(f"**分配维修人员：** {assigned_worker.real_name if assigned_worker else '未知'}")
                
                if selected_repair.start_time:
                    st.write(f"**开始处理时间：** {selected_repair.start_time.strftime('%Y-%m-%d %H:%M')}")
            
            # 处理报修表单
            st.markdown("---")
            st.subheader("⚙️ 处理操作")
            
            # 获取所有用户（维修人员）
            all_users = db.query(User).filter(User.is_active == True).all()
            user_options = ["未分配"] + [f"{u.id} - {u.real_name}" for u in all_users]
            
            # 找到当前分配的维修人员索引
            current_user_index = 0
            if selected_repair.assigned_to:
                for i, option in enumerate(user_options):
                    if option.startswith(f"{selected_repair.assigned_to} - "):
                        current_user_index = i
                        break
            
            # 状态转换
            status_options = ["待处理", "处理中", "已完成"]
            current_status_index = status_options.index(selected_repair.status)
            
            with st.form("process_repair_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    # 分配维修人员
                    assigned_user = st.selectbox(
                        "分配维修人员",
                        user_options,
                        index=current_user_index
                    )
                    
                    # 状态更新
                    new_status = st.selectbox(
                        "更新状态",
                        status_options,
                        index=current_status_index
                    )
                    
                    # 维修费用
                    cost = st.number_input(
                        "维修费用(元)",
                        min_value=0.0,
                        value=selected_repair.cost,
                        step=0.01
                    )
                
                with col2:
                    # 处理结果
                    result = st.text_area(
                        "处理结果",
                        value=selected_repair.result or "",
                        placeholder="请输入处理结果",
                        height=150
                    )
                    
                    # 备注
                    remark = st.text_area(
                        "备注",
                        value=selected_repair.remark or "",
                        placeholder="请输入备注信息（选填）",
                        height=100
                    )
                
                submit_button = st.form_submit_button("保存处理", use_container_width=True, type="primary")
                
                if submit_button:
                    # 解析分配的用户ID
                    assigned_to = None
                    if assigned_user != "未分配":
                        assigned_to = int(assigned_user.split(" - ")[0])
                    
                    # 更新报修记录
                    selected_repair.assigned_to = assigned_to
                    selected_repair.status = new_status
                    selected_repair.cost = cost
                    selected_repair.result = result
                    selected_repair.remark = remark
                    selected_repair.updated_at = datetime.now()
                    
                    # 如果状态变为处理中且没有开始时间，设置开始时间
                    if new_status == "处理中" and not selected_repair.start_time:
                        selected_repair.start_time = datetime.now()
                    
                    # 如果状态变为已完成且没有完成时间，设置完成时间
                    if new_status == "已完成" and not selected_repair.complete_time:
                        selected_repair.complete_time = datetime.now()
                    
                    try:
                        db.commit()
                        st.success(f"报修处理成功！当前状态：{new_status}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"处理失败：{e}")
    else:
        st.success("🎉 暂无待处理的报修！所有报修均已完成。")

elif operation == "编辑报修":
    st.subheader("✏️ 编辑报修信息")
    
    # 选择要编辑的报修
    all_repairs = db.query(Repair).order_by(Repair.repair_date.desc()).all()
    
    if all_repairs:
        # 创建报修选择列表
        repair_options = []
        for repair in all_repairs:
            house = db.query(House).filter(House.id == repair.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            repair_options.append(
                f"{repair.id} - {house_info} - {repair.repair_type} - {repair.reporter_name} ({repair.status})"
            )
        
        selected_repair_option = st.selectbox(
            "选择要编辑的报修",
            repair_options,
            index=0
        )
        
        # 解析选择的报修ID
        selected_repair_id = int(selected_repair_option.split(" - ")[0])
        selected_repair = db.query(Repair).filter(Repair.id == selected_repair_id).first()
        
        if selected_repair:
            with st.form("edit_repair_form"):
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
                        if option.startswith(f"{selected_repair.house_id} - "):
                            current_house_index = i
                            break
                    
                    selected_house = st.selectbox(
                        "选择房屋 *",
                        house_options,
                        index=current_house_index
                    )
                    
                    # 报修人信息
                    reporter_name = st.text_input(
                        "报修人 *",
                        value=selected_repair.reporter_name,
                        placeholder="请输入报修人姓名"
                    )
                    reporter_phone = st.text_input(
                        "联系电话 *",
                        value=selected_repair.reporter_phone,
                        placeholder="请输入联系电话"
                    )
                    
                    # 报修类型
                    repair_types = ["水电维修", "管道疏通", "门窗维修", "家电维修", "其他"]
                    current_type_index = repair_types.index(selected_repair.repair_type) if selected_repair.repair_type in repair_types else 0
                    repair_type = st.selectbox(
                        "报修类型 *",
                        repair_types,
                        index=current_type_index
                    )
                
                with col2:
                    # 报修日期
                    repair_date_value = selected_repair.repair_date.date() if selected_repair.repair_date else date.today()
                    repair_date = st.date_input(
                        "报修日期",
                        value=repair_date_value
                    )
                    
                    # 紧急程度
                    urgencies = ["一般", "紧急", "非常紧急"]
                    current_urgency_index = urgencies.index(selected_repair.urgency) if selected_repair.urgency in urgencies else 0
                    urgency = st.selectbox(
                        "紧急程度",
                        urgencies,
                        index=current_urgency_index
                    )
                    
                    # 状态
                    statuses = ["待处理", "处理中", "已完成"]
                    current_status_index = statuses.index(selected_repair.status) if selected_repair.status in statuses else 0
                    status = st.selectbox(
                        "状态",
                        statuses,
                        index=current_status_index
                    )
                    
                    # 问题描述
                    description = st.text_area(
                        "问题描述 *",
                        value=selected_repair.description,
                        placeholder="请详细描述报修问题",
                        height=100
                    )
                
                submit_button = st.form_submit_button("保存修改", use_container_width=True)
                
                if submit_button:
                    # 验证必填字段
                    if not selected_house or not reporter_name or not reporter_phone or not description:
                        st.error("请填写所有必填字段（带 * 的字段）")
                    else:
                        # 解析房屋ID
                        house_id = int(selected_house.split(" - ")[0])
                        
                        # 更新报修记录
                        selected_repair.house_id = house_id
                        selected_repair.repair_date = datetime.combine(repair_date, datetime.min.time())
                        selected_repair.reporter_name = reporter_name
                        selected_repair.reporter_phone = reporter_phone
                        selected_repair.repair_type = repair_type
                        selected_repair.urgency = urgency
                        selected_repair.status = status
                        selected_repair.description = description
                        selected_repair.updated_at = datetime.now()
                        
                        try:
                            db.commit()
                            st.success(f"报修信息更新成功！")
                        except Exception as e:
                            db.rollback()
                            st.error(f"更新失败：{e}")
    else:
        st.info("暂无报修记录可编辑")
