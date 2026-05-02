import streamlit as st
import pandas as pd
from datetime import datetime
from sqlalchemy import or_
from config import SessionLocal
from models import Payment, House, Owner

# 设置页面配置
st.set_page_config(page_title="缴费管理 - 物业小区房屋管理系统", page_icon="💰", layout="wide")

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

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>💰 缴费管理</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()

# 侧边栏操作选项
st.sidebar.markdown("### 📋 操作选项")
operation = st.sidebar.radio(
    "选择操作",
    ["查看缴费列表", "添加缴费记录", "编辑缴费记录", "处理缴费"],
    index=0
)

# 根据操作显示不同内容
if operation == "查看缴费列表":
    # 搜索和筛选
    st.subheader("🔍 搜索和筛选")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        search_keyword = st.text_input("搜索（房号/业主）", placeholder="请输入关键词")
    with col2:
        payment_type_filter = st.selectbox(
            "缴费类型",
            ["全部", "物业费", "水费", "电费"],
            index=0
        )
    with col3:
        status_filter = st.selectbox(
            "缴费状态",
            ["全部", "待缴费", "已缴费", "已逾期"],
            index=0
        )
    with col4:
        billing_month = st.text_input("账单月份（YYYY-MM）", placeholder="例如：2024-01")
    
    # 构建查询
    query = db.query(Payment)
    
    if search_keyword:
        # 关联房屋表和业主表进行查询
        query = query.join(House, Payment.house_id == House.id).outerjoin(Owner, Payment.owner_id == Owner.id).filter(
            or_(
                House.building.contains(search_keyword),
                House.unit.contains(search_keyword),
                House.room_number.contains(search_keyword),
                Owner.name.contains(search_keyword)
            )
        )
    
    if payment_type_filter != "全部":
        query = query.filter(Payment.payment_type == payment_type_filter)
    
    if status_filter != "全部":
        query = query.filter(Payment.status == status_filter)
    
    if billing_month:
        query = query.filter(Payment.billing_month == billing_month)
    
    # 执行查询
    payments = query.order_by(Payment.billing_month.desc()).all()
    
    # 显示缴费列表
    if payments:
        st.subheader("📋 缴费列表")
        
        # 准备数据
        payment_data = []
        for payment in payments:
            # 获取房屋信息
            house = db.query(House).filter(House.id == payment.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            
            # 获取业主信息
            owner = db.query(Owner).filter(Owner.id == payment.owner_id).first() if payment.owner_id else None
            owner_name = owner.name if owner else "未知"
            
            payment_data.append({
                'ID': payment.id,
                '房号': house_info,
                '业主': owner_name,
                '缴费类型': payment.payment_type,
                '账单月份': payment.billing_month,
                '金额(元)': payment.amount,
                '状态': payment.status,
                '缴费时间': payment.paid_at.strftime('%Y-%m-%d %H:%M') if payment.paid_at else '-',
                '缴费方式': payment.payment_method or '-'
            })
        
        payment_df = pd.DataFrame(payment_data)
        
        # 使用 st.dataframe 显示数据
        st.dataframe(
            payment_df,
            column_config={
                'ID': st.column_config.NumberColumn('ID', width='small'),
                '房号': st.column_config.TextColumn('房号', width='small'),
                '业主': st.column_config.TextColumn('业主', width='small'),
                '缴费类型': st.column_config.SelectboxColumn(
                    '缴费类型',
                    options=['物业费', '水费', '电费'],
                    width='small'
                ),
                '账单月份': st.column_config.TextColumn('账单月份', width='small'),
                '金额(元)': st.column_config.NumberColumn('金额(元)', width='small', format="%.2f"),
                '状态': st.column_config.SelectboxColumn(
                    '状态',
                    options=['待缴费', '已缴费', '已逾期'],
                    width='small'
                ),
                '缴费时间': st.column_config.TextColumn('缴费时间', width='medium'),
                '缴费方式': st.column_config.TextColumn('缴费方式', width='small')
            },
            use_container_width=True,
            hide_index=True
        )
        
        # 显示统计信息
        st.markdown("---")
        st.subheader("📊 统计信息")
        
        total_count = len(payments)
        paid_count = len([p for p in payments if p.status == '已缴费'])
        pending_count = len([p for p in payments if p.status == '待缴费'])
        overdue_count = len([p for p in payments if p.status == '已逾期'])
        
        # 计算金额
        total_amount = sum(p.amount for p in payments)
        paid_amount = sum(p.amount for p in payments if p.status == '已缴费')
        pending_amount = sum(p.amount for p in payments if p.status == '待缴费')
        overdue_amount = sum(p.amount for p in payments if p.status == '已逾期')
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总记录数", total_count, f"¥{total_amount:.2f}")
        with col2:
            st.metric("已缴费", paid_count, f"¥{paid_amount:.2f}")
        with col3:
            st.metric("待缴费", pending_count, f"¥{pending_amount:.2f}")
        with col4:
            st.metric("已逾期", overdue_count, f"¥{overdue_amount:.2f}")
    else:
        st.info("暂无符合条件的缴费记录")

elif operation == "添加缴费记录":
    st.subheader("➕ 添加新缴费记录")
    
    with st.form("add_payment_form"):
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
            
            # 选择缴费类型
            payment_type = st.selectbox("缴费类型 *", ["物业费", "水费", "电费"])
            
            # 账单月份
            billing_month = st.text_input("账单月份 *", value=datetime.now().strftime('%Y-%m'), placeholder="例如：2024-01")
            
            # 金额
            amount = st.number_input("金额(元) *", min_value=0.0, value=0.0, step=0.01)
        
        with col2:
            # 状态
            status = st.selectbox("状态", ["待缴费", "已缴费", "已逾期"])
            
            # 缴费方式（仅当已缴费时显示）
            payment_method = None
            if status == "已缴费":
                payment_method = st.selectbox("缴费方式", ["现金", "微信", "支付宝", "银行转账"])
            
            # 备注
            remark = st.text_area("备注", placeholder="请输入备注信息（选填）")
        
        submit_button = st.form_submit_button("添加缴费记录", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not selected_house or not billing_month or not amount:
                st.error("请填写所有必填字段（带 * 的字段）")
            else:
                # 解析房屋ID
                house_id = int(selected_house.split(" - ")[0])
                
                # 找到对应的业主
                owner = db.query(Owner).filter(Owner.house_id == house_id, Owner.is_active == True).first()
                
                # 创建新缴费记录
                new_payment = Payment(
                    house_id=house_id,
                    owner_id=owner.id if owner else None,
                    payment_type=payment_type,
                    billing_month=billing_month,
                    amount=amount,
                    status=status,
                    paid_at=datetime.now() if status == "已缴费" else None,
                    payment_method=payment_method,
                    remark=remark
                )
                
                try:
                    db.add(new_payment)
                    db.commit()
                    st.success(f"缴费记录添加成功：{payment_type} - {billing_month}")
                except Exception as e:
                    db.rollback()
                    st.error(f"添加失败：{e}")

elif operation == "编辑缴费记录":
    st.subheader("✏️ 编辑缴费记录")
    
    # 选择要编辑的缴费记录
    all_payments = db.query(Payment).order_by(Payment.billing_month.desc()).all()
    
    if all_payments:
        # 创建缴费记录选择列表
        payment_options = []
        for payment in all_payments:
            house = db.query(House).filter(House.id == payment.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            payment_options.append(
                f"{payment.id} - {house_info} - {payment.payment_type} - {payment.billing_month} ({payment.status})"
            )
        
        selected_payment_option = st.selectbox(
            "选择要编辑的缴费记录",
            payment_options,
            index=0
        )
        
        # 解析选择的缴费记录ID
        selected_payment_id = int(selected_payment_option.split(" - ")[0])
        selected_payment = db.query(Payment).filter(Payment.id == selected_payment_id).first()
        
        if selected_payment:
            with st.form("edit_payment_form"):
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
                        if option.startswith(f"{selected_payment.house_id} - "):
                            current_house_index = i
                            break
                    
                    selected_house = st.selectbox(
                        "选择房屋 *",
                        house_options,
                        index=current_house_index
                    )
                    
                    # 选择缴费类型
                    payment_type = st.selectbox(
                        "缴费类型 *",
                        ["物业费", "水费", "电费"],
                        index=["物业费", "水费", "电费"].index(selected_payment.payment_type)
                    )
                    
                    # 账单月份
                    billing_month = st.text_input(
                        "账单月份 *",
                        value=selected_payment.billing_month,
                        placeholder="例如：2024-01"
                    )
                    
                    # 金额
                    amount = st.number_input(
                        "金额(元) *",
                        min_value=0.0,
                        value=selected_payment.amount,
                        step=0.01
                    )
                
                with col2:
                    # 状态
                    status = st.selectbox(
                        "状态",
                        ["待缴费", "已缴费", "已逾期"],
                        index=["待缴费", "已缴费", "已逾期"].index(selected_payment.status)
                    )
                    
                    # 缴费方式（仅当已缴费时显示）
                    payment_method = selected_payment.payment_method
                    if status == "已缴费":
                        payment_methods = ["现金", "微信", "支付宝", "银行转账"]
                        current_method_index = 0
                        if payment_method in payment_methods:
                            current_method_index = payment_methods.index(payment_method)
                        payment_method = st.selectbox(
                            "缴费方式",
                            payment_methods,
                            index=current_method_index
                        )
                    
                    # 备注
                    remark = st.text_area(
                        "备注",
                        value=selected_payment.remark or "",
                        placeholder="请输入备注信息（选填）"
                    )
                
                submit_button = st.form_submit_button("保存修改", use_container_width=True)
                
                if submit_button:
                    # 验证必填字段
                    if not selected_house or not billing_month or not amount:
                        st.error("请填写所有必填字段（带 * 的字段）")
                    else:
                        # 解析房屋ID
                        house_id = int(selected_house.split(" - ")[0])
                        
                        # 找到对应的业主
                        owner = db.query(Owner).filter(Owner.house_id == house_id, Owner.is_active == True).first()
                        
                        # 更新缴费记录
                        selected_payment.house_id = house_id
                        selected_payment.owner_id = owner.id if owner else None
                        selected_payment.payment_type = payment_type
                        selected_payment.billing_month = billing_month
                        selected_payment.amount = amount
                        selected_payment.status = status
                        selected_payment.paid_at = datetime.now() if status == "已缴费" and not selected_payment.paid_at else selected_payment.paid_at
                        selected_payment.payment_method = payment_method if status == "已缴费" else None
                        selected_payment.remark = remark
                        selected_payment.updated_at = datetime.now()
                        
                        try:
                            db.commit()
                            st.success(f"缴费记录更新成功：{payment_type} - {billing_month}")
                        except Exception as e:
                            db.rollback()
                            st.error(f"更新失败：{e}")
    else:
        st.info("暂无缴费记录可编辑")

elif operation == "处理缴费":
    st.subheader("💳 处理缴费")
    
    # 只显示待缴费和已逾期的记录
    pending_payments = db.query(Payment).filter(
        or_(Payment.status == '待缴费', Payment.status == '已逾期')
    ).order_by(Payment.billing_month.desc()).all()
    
    if pending_payments:
        # 创建缴费记录选择列表
        payment_options = []
        for payment in pending_payments:
            house = db.query(House).filter(House.id == payment.house_id).first()
            house_info = f"{house.building}{house.unit}{house.room_number}" if house else "未知"
            payment_options.append(
                f"{payment.id} - {house_info} - {payment.payment_type} - {payment.billing_month} - ¥{payment.amount:.2f} ({payment.status})"
            )
        
        selected_payment_option = st.selectbox(
            "选择要处理的缴费记录",
            payment_options,
            index=0
        )
        
        # 解析选择的缴费记录ID
        selected_payment_id = int(selected_payment_option.split(" - ")[0])
        selected_payment = db.query(Payment).filter(Payment.id == selected_payment_id).first()
        
        if selected_payment:
            # 获取房屋和业主信息
            house = db.query(House).filter(House.id == selected_payment.house_id).first()
            owner = db.query(Owner).filter(Owner.id == selected_payment.owner_id).first() if selected_payment.owner_id else None
            
            # 显示缴费信息
            st.markdown("### 缴费信息")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**房号：** {house.building}{house.unit}{house.room_number}")
                st.write(f"**业主：** {owner.name if owner else '未知'}")
                st.write(f"**缴费类型：** {selected_payment.payment_type}")
            with col2:
                st.write(f"**账单月份：** {selected_payment.billing_month}")
                st.write(f"**当前状态：** {selected_payment.status}")
                st.write(f"**应缴金额：** ¥{selected_payment.amount:.2f}")
            
            # 处理缴费表单
            with st.form("process_payment_form"):
                payment_method = st.selectbox("缴费方式", ["现金", "微信", "支付宝", "银行转账"])
                remark = st.text_area("备注", placeholder="请输入备注信息（选填）")
                
                submit_button = st.form_submit_button("确认缴费", use_container_width=True, type="primary")
                
                if submit_button:
                    # 更新缴费记录
                    selected_payment.status = "已缴费"
                    selected_payment.paid_at = datetime.now()
                    selected_payment.payment_method = payment_method
                    selected_payment.remark = remark
                    selected_payment.updated_at = datetime.now()
                    
                    try:
                        db.commit()
                        st.success(f"缴费处理成功！已收 ¥{selected_payment.amount:.2f}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"处理失败：{e}")
    else:
        st.success("🎉 暂无待处理的缴费记录！所有费用均已结清。")
