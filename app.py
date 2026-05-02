import streamlit as st
from config import PAGE_CONFIG, SessionLocal
from models import User

# 设置页面配置
st.set_page_config(**PAGE_CONFIG)

# 初始化数据库会话
def get_db():
    if 'db' not in st.session_state:
        st.session_state.db = SessionLocal()
    return st.session_state.db

# 用户认证函数
def authenticate(username, password):
    db = get_db()
    user = db.query(User).filter(User.username == username, User.password == password).first()
    return user

# 登录页面
def login_page():
    st.markdown("<h1 style='text-align: center; color: #4a89dc;'>🏘️ 物业小区房屋管理系统</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center;'>请登录以继续使用系统</p>", unsafe_allow_html=True)
    
    with st.form("login_form"):
        username = st.text_input("用户名", placeholder="请输入用户名")
        password = st.text_input("密码", type="password", placeholder="请输入密码")
        submit_button = st.form_submit_button("登录", use_container_width=True)
        
        if submit_button:
            if not username or not password:
                st.error("请输入用户名和密码")
            else:
                user = authenticate(username, password)
                if user:
                    st.session_state.user = user
                    st.session_state.logged_in = True
                    st.success(f"登录成功！欢迎 {user.real_name}")
                    st.rerun()
                else:
                    st.error("用户名或密码错误")
    
    st.markdown("---")
    st.markdown("<p style='text-align: center; color: #999;'>© 2024 物业小区房屋管理系统 | 版本 1.0</p>", unsafe_allow_html=True)

# 主应用函数
def main():
    # 检查登录状态
    if 'logged_in' not in st.session_state or not st.session_state.logged_in:
        login_page()
    else:
        # 侧边栏用户信息
        user = st.session_state.user
        with st.sidebar:
            st.markdown(f"### 👤 {user.real_name}")
            st.markdown(f"**角色:** { '管理员' if user.role == 'admin' else '操作员' }")
            st.markdown(f"**电话:** {user.phone}")
            
            if st.button("退出登录", use_container_width=True):
                st.session_state.clear()
                st.rerun()
            
            st.markdown("---")
            
        # 主页面内容
        st.markdown(f"<h1 style='text-align: center; color: #4a89dc;'>🏘️ 物业小区房屋管理系统</h1>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align: center;'>欢迎使用系统，{user.real_name}！请从左侧菜单选择功能模块。</p>", unsafe_allow_html=True)
        
        # 显示系统概览
        st.markdown("---")
        st.subheader("📋 系统功能概览")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("""
            <div style='background-color: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center;'>
                <h3>🏢 房屋管理</h3>
                <p>管理楼栋、单元、房号信息</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div style='background-color: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center;'>
                <h3>👤 业主管理</h3>
                <p>管理业主和住户信息</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div style='background-color: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center;'>
                <h3>💰 缴费管理</h3>
                <p>管理物业费、水费、电费</p>
            </div>
            """, unsafe_allow_html=True)
        
        col4, col5, col6 = st.columns(3)
        with col4:
            st.markdown("""
            <div style='background-color: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center;'>
                <h3>🔧 报修管理</h3>
                <p>处理业主报修请求</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col5:
            st.markdown("""
            <div style='background-color: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center;'>
                <h3>🚗 车位管理</h3>
                <p>管理车位使用情况</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col6:
            st.markdown("""
            <div style='background-color: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center;'>
                <h3>📊 数据统计</h3>
                <p>查看入住率和欠费统计</p>
            </div>
            """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
