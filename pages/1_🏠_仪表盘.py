import streamlit as st
import pandas as pd
from datetime import datetime
from config import SessionLocal
from models import House, Owner, Payment, Repair, ParkingSpace, User

# 设置页面配置
st.set_page_config(page_title="仪表盘 - 物业小区房屋管理系统", page_icon="🏠", layout="wide")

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

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>📊 系统仪表盘</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()

# 计算关键指标
total_houses = db.query(House).count()
occupied_houses = db.query(House).filter(House.status == '已入住').count()
vacant_houses = db.query(House).filter(House.status == '空置').count()
occupancy_rate = (occupied_houses / total_houses * 100) if total_houses > 0 else 0

total_owners = db.query(Owner).filter(Owner.is_active == True).count()
total_parking_spaces = db.query(ParkingSpace).count()
used_parking_spaces = db.query(ParkingSpace).filter(ParkingSpace.status == '已使用').count()

pending_payments = db.query(Payment).filter(Payment.status == '待缴费').count()
overdue_payments = db.query(Payment).filter(Payment.status == '已逾期').count()

pending_repairs = db.query(Repair).filter(Repair.status == '待处理').count()
processing_repairs = db.query(Repair).filter(Repair.status == '处理中').count()

# 显示关键指标卡片
st.subheader("📈 关键指标")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div style='background-color: #e8f4f8; padding: 20px; border-radius: 10px; text-align: center;'>
        <h3>🏢 房屋总数</h3>
        <p style='font-size: 24px; font-weight: bold;'>{total_houses}</p>
        <p style='color: #666;'>已入住: {occupied_houses} | 空置: {vacant_houses}</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div style='background-color: #f0f8ff; padding: 20px; border-radius: 10px; text-align: center;'>
        <h3>👥 入住率</h3>
        <p style='font-size: 24px; font-weight: bold;'>{occupancy_rate:.1f}%</p>
        <p style='color: #666;'>业主总数: {total_owners}</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div style='background-color: #fff8e1; padding: 20px; border-radius: 10px; text-align: center;'>
        <h3>💰 欠费情况</h3>
        <p style='font-size: 24px; font-weight: bold;'>{pending_payments + overdue_payments}</p>
        <p style='color: #666;'>待缴费: {pending_payments} | 已逾期: {overdue_payments}</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div style='background-color: #fce4ec; padding: 20px; border-radius: 10px; text-align: center;'>
        <h3>🔧 报修状态</h3>
        <p style='font-size: 24px; font-weight: bold;'>{pending_repairs + processing_repairs}</p>
        <p style='color: #666;'>待处理: {pending_repairs} | 处理中: {processing_repairs}</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# 显示图表和统计
col1, col2 = st.columns(2)

with col1:
    st.subheader("🏢 房屋状态分布")
    # 准备数据
    house_status_data = {
        '状态': ['已入住', '空置', '已出租'],
        '数量': [
            db.query(House).filter(House.status == '已入住').count(),
            db.query(House).filter(House.status == '空置').count(),
            db.query(House).filter(House.status == '已出租').count()
        ]
    }
    house_status_df = pd.DataFrame(house_status_data)
    st.bar_chart(house_status_df.set_index('状态'))

with col2:
    st.subheader("💰 缴费类型分布")
    # 获取缴费数据 - 分为三种状态：已缴费、待缴费、已逾期
    import plotly.graph_objects as go
    
    payment_types = ['物业费', '水费', '电费']
    
    # 准备数据
    paid_counts = []
    pending_counts = []
    overdue_counts = []
    
    for ptype in payment_types:
        # 统计已缴费数量
        paid_count = db.query(Payment).filter(
            Payment.payment_type == ptype,
            Payment.status == '已缴费'
        ).count()
        paid_counts.append(paid_count)
        
        # 统计待缴费数量（未逾期）
        pending_count = db.query(Payment).filter(
            Payment.payment_type == ptype,
            Payment.status == '待缴费'
        ).count()
        pending_counts.append(pending_count)
        
        # 统计已逾期数量
        overdue_count = db.query(Payment).filter(
            Payment.payment_type == ptype,
            Payment.status == '已逾期'
        ).count()
        overdue_counts.append(overdue_count)
    
    # 使用 Plotly 创建分组柱状图（不叠加）
    fig = go.Figure()
    
    # 添加已缴费柱子（绿色）
    fig.add_trace(go.Bar(
        x=payment_types,
        y=paid_counts,
        name='已缴费',
        marker_color='#4CAF50',
        text=paid_counts,
        textposition='auto'
    ))
    
    # 添加待缴费柱子（橙色）
    fig.add_trace(go.Bar(
        x=payment_types,
        y=pending_counts,
        name='待缴费',
        marker_color='#FF9800',
        text=pending_counts,
        textposition='auto'
    ))
    
    # 添加已逾期柱子（红色）
    fig.add_trace(go.Bar(
        x=payment_types,
        y=overdue_counts,
        name='已逾期',
        marker_color='#F44336',
        text=overdue_counts,
        textposition='auto'
    ))
    
    # 更新布局
    fig.update_layout(
        barmode='group',  # 分组模式，不叠加
        xaxis_title='缴费类型',
        yaxis_title='数量',
        legend_title='状态',
        showlegend=True,
        height=400
    )
    
    # 显示图表
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# 显示最近的活动
col1, col2 = st.columns(2)

with col1:
    st.subheader("📋 最近报修")
    # 获取最近10条报修
    recent_repairs = db.query(Repair).order_by(Repair.repair_date.desc()).limit(10).all()
    
    if recent_repairs:
        repair_data = []
        for repair in recent_repairs:
            house = db.query(House).filter(House.id == repair.house_id).first()
            repair_data.append({
                '报修日期': repair.repair_date.strftime('%Y-%m-%d'),
                '房号': f"{house.building}{house.unit}{house.room_number}" if house else '未知',
                '类型': repair.repair_type,
                '状态': repair.status,
                '紧急程度': repair.urgency
            })
        
        repair_df = pd.DataFrame(repair_data)
        st.dataframe(repair_df, use_container_width=True)
    else:
        st.info("暂无报修记录")

with col2:
    st.subheader("💰 最近缴费")
    # 获取最近10条缴费
    recent_payments = db.query(Payment).filter(
        Payment.status == '已缴费'
    ).order_by(Payment.paid_at.desc()).limit(10).all()
    
    if recent_payments:
        payment_data = []
        for payment in recent_payments:
            house = db.query(House).filter(House.id == payment.house_id).first()
            payment_data.append({
                '缴费日期': payment.paid_at.strftime('%Y-%m-%d') if payment.paid_at else '未知',
                '房号': f"{house.building}{house.unit}{house.room_number}" if house else '未知',
                '类型': payment.payment_type,
                '金额': payment.amount,
                '月份': payment.billing_month
            })
        
        payment_df = pd.DataFrame(payment_data)
        st.dataframe(payment_df, use_container_width=True)
    else:
        st.info("暂无缴费记录")
