import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
from sqlalchemy import func, desc
from config import SessionLocal
from models import House, Owner, Payment, Repair, ParkingSpace, User

# 设置页面配置
st.set_page_config(page_title="数据统计 - 物业小区房屋管理系统", page_icon="📊", layout="wide")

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

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>📊 数据统计</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()

# 侧边栏统计选项
st.sidebar.markdown("### 📈 统计选项")
stats_category = st.sidebar.radio(
    "选择统计类别",
    ["整体概览", "房屋统计", "缴费统计", "报修统计", "车位统计"],
    index=0
)

# 根据统计类别显示不同内容
if stats_category == "整体概览":
    st.subheader("📈 整体概览")
    
    # 计算关键指标
    total_houses = db.query(House).count()
    occupied_houses = db.query(House).filter(House.status == '已入住').count()
    occupancy_rate = (occupied_houses / total_houses * 100) if total_houses > 0 else 0
    
    total_owners = db.query(Owner).filter(Owner.is_active == True).count()
    
    total_payments = db.query(Payment).count()
    pending_payments = db.query(Payment).filter(Payment.status == '待缴费').count()
    overdue_payments = db.query(Payment).filter(Payment.status == '已逾期').count()
    total_owed = db.query(func.sum(Payment.amount)).filter(
        Payment.status.in_(['待缴费', '已逾期'])
    ).scalar() or 0.0
    
    total_repairs = db.query(Repair).count()
    pending_repairs = db.query(Repair).filter(Repair.status == '待处理').count()
    processing_repairs = db.query(Repair).filter(Repair.status == '处理中').count()
    
    total_parking = db.query(ParkingSpace).count()
    used_parking = db.query(ParkingSpace).filter(
        ParkingSpace.status.in_(['已使用', '已出售', '已出租'])
    ).count()
    parking_usage_rate = (used_parking / total_parking * 100) if total_parking > 0 else 0
    
    # 显示关键指标卡片
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div style='background-color: #e8f4f8; padding: 20px; border-radius: 10px; text-align: center;'>
            <h3>🏢 房屋统计</h3>
            <p style='font-size: 24px; font-weight: bold;'>{total_houses}</p>
            <p style='color: #666;'>入住率: {occupancy_rate:.1f}%</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div style='background-color: #f0f8ff; padding: 20px; border-radius: 10px; text-align: center;'>
            <h3>💰 欠费统计</h3>
            <p style='font-size: 24px; font-weight: bold;'>¥{total_owed:.2f}</p>
            <p style='color: #666;'>待缴: {pending_payments} | 逾期: {overdue_payments}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div style='background-color: #fff8e1; padding: 20px; border-radius: 10px; text-align: center;'>
            <h3>🔧 报修统计</h3>
            <p style='font-size: 24px; font-weight: bold;'>{total_repairs}</p>
            <p style='color: #666;'>待处理: {pending_repairs} | 处理中: {processing_repairs}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div style='background-color: #fce4ec; padding: 20px; border-radius: 10px; text-align: center;'>
            <h3>🚗 车位统计</h3>
            <p style='font-size: 24px; font-weight: bold;'>{total_parking}</p>
            <p style='color: #666;'>使用率: {parking_usage_rate:.1f}%</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 显示图表
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🏢 房屋状态分布")
        house_status_data = {
            '状态': ['已入住', '空置', '已出租'],
            '数量': [
                db.query(House).filter(House.status == '已入住').count(),
                db.query(House).filter(House.status == '空置').count(),
                db.query(House).filter(House.status == '已出租').count()
            ]
        }
        house_status_df = pd.DataFrame(house_status_data)
        fig = px.pie(house_status_df, values='数量', names='状态', title='房屋状态分布',
                    color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🚗 车位状态分布")
        parking_status_data = {
            '状态': ['空置', '已使用', '已出售', '已出租'],
            '数量': [
                db.query(ParkingSpace).filter(ParkingSpace.status == '空置').count(),
                db.query(ParkingSpace).filter(ParkingSpace.status == '已使用').count(),
                db.query(ParkingSpace).filter(ParkingSpace.status == '已出售').count(),
                db.query(ParkingSpace).filter(ParkingSpace.status == '已出租').count()
            ]
        }
        parking_status_df = pd.DataFrame(parking_status_data)
        fig = px.pie(parking_status_df, values='数量', names='状态', title='车位状态分布',
                    color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig, use_container_width=True)

elif stats_category == "房屋统计":
    st.subheader("🏢 房屋统计")
    
    # 按楼栋统计
    st.markdown("### 按楼栋统计")
    building_stats = db.query(
        House.building,
        func.count(House.id).label('总数'),
        func.sum(func.case((House.status == '已入住', 1), else_=0)).label('已入住'),
        func.sum(func.case((House.status == '空置', 1), else_=0)).label('空置'),
        func.sum(func.case((House.status == '已出租', 1), else_=0)).label('已出租'),
        func.avg(House.area).label('平均面积')
    ).group_by(House.building).all()
    
    if building_stats:
        building_data = []
        for stat in building_stats:
            building_data.append({
                '楼栋': stat.building,
                '房屋总数': stat.总数,
                '已入住': stat.已入住,
                '空置': stat.空置,
                '已出租': stat.已出租,
                '入住率': f"{(stat.已入住 / stat.总数 * 100):.1f}%" if stat.总数 > 0 else "0%",
                '平均面积(㎡)': f"{stat.平均面积:.1f}" if stat.平均面积 else "0.0"
            })
        
        building_df = pd.DataFrame(building_data)
        st.dataframe(building_df, use_container_width=True, hide_index=True)
        
        # 可视化
        st.markdown("### 各楼栋入住率对比")
        fig = px.bar(building_df, x='楼栋', y=['已入住', '空置', '已出租'], 
                    title='各楼栋房屋状态对比', barmode='stack',
                    color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无房屋数据")
    
    st.markdown("---")
    
    # 按户型统计
    st.markdown("### 按户型统计")
    house_type_stats = db.query(
        House.house_type,
        func.count(House.id).label('总数'),
        func.avg(House.area).label('平均面积')
    ).filter(House.house_type.isnot(None)).group_by(House.house_type).all()
    
    if house_type_stats:
        house_type_data = []
        for stat in house_type_stats:
            house_type_data.append({
                '户型': stat.house_type,
                '数量': stat.总数,
                '平均面积(㎡)': f"{stat.平均面积:.1f}" if stat.平均面积 else "0.0"
            })
        
        house_type_df = pd.DataFrame(house_type_data)
        st.dataframe(house_type_df, use_container_width=True, hide_index=True)
        
        # 可视化
        fig = px.pie(house_type_df, values='数量', names='户型', title='户型分布',
                    color_discrete_sequence=px.colors.qualitative.Set2)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无户型数据")

elif stats_category == "缴费统计":
    st.subheader("💰 缴费统计")
    
    # 日期范围筛选
    st.markdown("### 日期范围筛选")
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("开始日期", value=date.today().replace(month=1, day=1))
    with col2:
        end_date = st.date_input("结束日期", value=date.today())
    
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())
    
    # 按缴费类型统计
    st.markdown("### 按缴费类型统计")
    payment_type_stats = db.query(
        Payment.payment_type,
        func.count(Payment.id).label('总笔数'),
        func.sum(Payment.amount).label('总金额'),
        func.sum(func.case((Payment.status == '已缴费', Payment.amount), else_=0)).label('已缴金额'),
        func.sum(func.case((Payment.status.in_(['待缴费', '已逾期']), Payment.amount), else_=0)).label('欠缴金额')
    ).filter(
        Payment.created_at.between(start_datetime, end_datetime)
    ).group_by(Payment.payment_type).all()
    
    if payment_type_stats:
        payment_type_data = []
        for stat in payment_type_stats:
            payment_type_data.append({
                '缴费类型': stat.payment_type,
                '总笔数': stat.总笔数,
                '总金额(元)': f"{stat.总金额:.2f}" if stat.总金额 else "0.00",
                '已缴金额(元)': f"{stat.已缴金额:.2f}" if stat.已缴金额 else "0.00",
                '欠缴金额(元)': f"{stat.欠缴金额:.2f}" if stat.欠缴金额 else "0.00"
            })
        
        payment_type_df = pd.DataFrame(payment_type_data)
        st.dataframe(payment_type_df, use_container_width=True, hide_index=True)
        
        # 可视化
        st.markdown("### 缴费类型金额对比")
        fig = px.bar(payment_type_df, x='缴费类型', y=['已缴金额(元)', '欠缴金额(元)'], 
                    title='各缴费类型已缴/欠缴金额对比', barmode='group',
                    color_discrete_sequence=['#4CAF50', '#FF5722'])
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无缴费数据")
    
    st.markdown("---")
    
    # 欠费统计
    st.markdown("### 欠费统计")
    overdue_stats = db.query(
        Payment.billing_month,
        func.count(Payment.id).label('欠缴笔数'),
        func.sum(Payment.amount).label('欠缴金额')
    ).filter(
        Payment.status.in_(['待缴费', '已逾期'])
    ).group_by(Payment.billing_month).order_by(Payment.billing_month.desc()).limit(12).all()
    
    if overdue_stats:
        overdue_data = []
        for stat in overdue_stats:
            overdue_data.append({
                '账单月份': stat.billing_month,
                '欠缴笔数': stat.欠缴笔数,
                '欠缴金额(元)': f"{stat.欠缴金额:.2f}" if stat.欠缴金额 else "0.00"
            })
        
        overdue_df = pd.DataFrame(overdue_data)
        st.dataframe(overdue_df, use_container_width=True, hide_index=True)
        
        # 可视化
        st.markdown("### 近12个月欠费趋势")
        fig = px.line(overdue_df.sort_values('账单月份'), x='账单月份', y='欠缴金额(元)', 
                    title='近12个月欠费趋势', markers=True,
                    color_discrete_sequence=['#FF5722'])
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("🎉 暂无欠费记录！")

elif stats_category == "报修统计":
    st.subheader("🔧 报修统计")
    
    # 日期范围筛选
    st.markdown("### 日期范围筛选")
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("开始日期", value=date.today().replace(month=1, day=1), key="repair_start")
    with col2:
        end_date = st.date_input("结束日期", value=date.today(), key="repair_end")
    
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())
    
    # 按报修类型统计
    st.markdown("### 按报修类型统计")
    repair_type_stats = db.query(
        Repair.repair_type,
        func.count(Repair.id).label('总数量'),
        func.sum(func.case((Repair.status == '待处理', 1), else_=0)).label('待处理'),
        func.sum(func.case((Repair.status == '处理中', 1), else_=0)).label('处理中'),
        func.sum(func.case((Repair.status == '已完成', 1), else_=0)).label('已完成'),
        func.sum(Repair.cost).label('总费用')
    ).filter(
        Repair.repair_date.between(start_datetime, end_datetime)
    ).group_by(Repair.repair_type).all()
    
    if repair_type_stats:
        repair_type_data = []
        for stat in repair_type_stats:
            repair_type_data.append({
                '报修类型': stat.repair_type,
                '总数量': stat.总数量,
                '待处理': stat.待处理,
                '处理中': stat.处理中,
                '已完成': stat.已完成,
                '完成率': f"{(stat.已完成 / stat.总数量 * 100):.1f}%" if stat.总数量 > 0 else "0%",
                '总费用(元)': f"{stat.总费用:.2f}" if stat.总费用 else "0.00"
            })
        
        repair_type_df = pd.DataFrame(repair_type_data)
        st.dataframe(repair_type_df, use_container_width=True, hide_index=True)
        
        # 可视化
        st.markdown("### 报修类型分布")
        fig = px.pie(repair_type_df, values='总数量', names='报修类型', title='报修类型分布',
                    color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无报修数据")
    
    st.markdown("---")
    
    # 按紧急程度统计
    st.markdown("### 按紧急程度统计")
    urgency_stats = db.query(
        Repair.urgency,
        func.count(Repair.id).label('数量')
    ).filter(
        Repair.repair_date.between(start_datetime, end_datetime)
    ).group_by(Repair.urgency).all()
    
    if urgency_stats:
        urgency_data = []
        for stat in urgency_stats:
            urgency_data.append({
                '紧急程度': stat.urgency,
                '数量': stat.数量
            })
        
        urgency_df = pd.DataFrame(urgency_data)
        st.dataframe(urgency_df, use_container_width=True, hide_index=True)
        
        # 可视化
        fig = px.bar(urgency_df, x='紧急程度', y='数量', 
                    title='紧急程度分布', color='紧急程度',
                    color_discrete_sequence=px.colors.qualitative.Set1)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无紧急程度数据")
    
    st.markdown("---")
    
    # 按状态统计
    st.markdown("### 按状态统计")
    status_stats = db.query(
        Repair.status,
        func.count(Repair.id).label('数量')
    ).group_by(Repair.status).all()
    
    if status_stats:
        status_data = []
        for stat in status_stats:
            status_data.append({
                '状态': stat.status,
                '数量': stat.数量
            })
        
        status_df = pd.DataFrame(status_data)
        st.dataframe(status_df, use_container_width=True, hide_index=True)
        
        # 可视化
        fig = px.pie(status_df, values='数量', names='状态', title='报修状态分布',
                    color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无状态数据")

elif stats_category == "车位统计":
    st.subheader("🚗 车位统计")
    
    # 按状态统计
    st.markdown("### 按状态统计")
    parking_status_stats = db.query(
        ParkingSpace.status,
        func.count(ParkingSpace.id).label('数量'),
        func.sum(ParkingSpace.monthly_fee).label('月费总额')
    ).group_by(ParkingSpace.status).all()
    
    if parking_status_stats:
        parking_status_data = []
        for stat in parking_status_stats:
            parking_status_data.append({
                '状态': stat.status,
                '数量': stat.数量,
                '占比': f"{(stat.数量 / db.query(ParkingSpace).count() * 100):.1f}%",
                '月费总额(元)': f"{stat.月费总额:.2f}" if stat.月费总额 else "0.00"
            })
        
        parking_status_df = pd.DataFrame(parking_status_data)
        st.dataframe(parking_status_df, use_container_width=True, hide_index=True)
        
        # 可视化
        st.markdown("### 车位状态分布")
        fig = px.pie(parking_status_df, values='数量', names='状态', title='车位状态分布',
                    color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无车位数据")
    
    st.markdown("---")
    
    # 按类型统计
    st.markdown("### 按类型统计")
    parking_type_stats = db.query(
        ParkingSpace.space_type,
        func.count(ParkingSpace.id).label('数量'),
        func.avg(ParkingSpace.monthly_fee).label('平均月费')
    ).group_by(ParkingSpace.space_type).all()
    
    if parking_type_stats:
        parking_type_data = []
        for stat in parking_type_stats:
            parking_type_data.append({
                '车位类型': stat.space_type,
                '数量': stat.数量,
                '平均月费(元)': f"{stat.平均月费:.2f}" if stat.平均月费 else "0.00"
            })
        
        parking_type_df = pd.DataFrame(parking_type_data)
        st.dataframe(parking_type_df, use_container_width=True, hide_index=True)
        
        # 可视化
        fig = px.bar(parking_type_df, x='车位类型', y='数量', 
                    title='车位类型分布', color='车位类型',
                    color_discrete_sequence=px.colors.qualitative.Set2)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无车位类型数据")
    
    st.markdown("---")
    
    # 收益统计
    st.markdown("### 收益统计")
    # 计算当前使用车位的月费总额
    used_parking = db.query(ParkingSpace).filter(
        ParkingSpace.status.in_(['已使用', '已出租'])
    ).all()
    
    total_monthly_fee = sum(p.monthly_fee for p in used_parking)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("已使用车位", len(used_parking))
    with col2:
        st.metric("月费总额", f"¥{total_monthly_fee:.2f}")
    with col3:
        st.metric("预估年收益", f"¥{total_monthly_fee * 12:.2f}")
