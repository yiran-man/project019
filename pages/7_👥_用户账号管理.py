import streamlit as st
import pandas as pd
from datetime import datetime
from sqlalchemy import or_
from config import SessionLocal
from models import User

# 设置页面配置
st.set_page_config(page_title="用户账号管理 - 物业小区房屋管理系统", page_icon="👥", layout="wide")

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
    
    # 检查是否为管理员
    current_user = st.session_state.user
    if current_user.role != 'admin':
        st.error("只有管理员可以访问此页面")
        st.stop()

check_login()

st.markdown("<h1 style='text-align: center; color: #4a89dc;'>👥 用户账号管理</h1>", unsafe_allow_html=True)
st.markdown("---")

# 获取数据库会话
db = get_db()
current_user = st.session_state.user

# 侧边栏操作选项
st.sidebar.markdown("### 📋 操作选项")
operation = st.sidebar.radio(
    "选择操作",
    ["查看用户列表", "添加用户", "编辑用户", "删除用户", "修改密码"],
    index=0
)

# 根据操作显示不同内容
if operation == "查看用户列表":
    # 搜索和筛选
    st.subheader("🔍 搜索和筛选")
    
    col1, col2 = st.columns(2)
    with col1:
        search_keyword = st.text_input("搜索（用户名/姓名/电话）", placeholder="请输入关键词")
    with col2:
        role_filter = st.selectbox(
            "角色筛选",
            ["全部", "管理员", "操作员"],
            index=0
        )
    
    # 构建查询
    query = db.query(User)
    
    if search_keyword:
        query = query.filter(
            or_(
                User.username.contains(search_keyword),
                User.real_name.contains(search_keyword),
                User.phone.contains(search_keyword)
            )
        )
    
    if role_filter != "全部":
        # 转换角色名称
        role_map = {"管理员": "admin", "操作员": "operator"}
        query = query.filter(User.role == role_map[role_filter])
    
    # 执行查询
    users = query.order_by(User.created_at.desc()).all()
    
    # 显示用户列表
    if users:
        st.subheader("📋 用户列表")
        
        # 准备数据
        user_data = []
        for user in users:
            user_data.append({
                'ID': user.id,
                '用户名': user.username,
                '真实姓名': user.real_name or '未填写',
                '电话': user.phone or '未填写',
                '角色': '管理员' if user.role == 'admin' else '操作员',
                '状态': '活跃' if user.is_active else '禁用',
                '创建时间': user.created_at.strftime('%Y-%m-%d %H:%M') if user.created_at else '未知',
                '最后更新': user.updated_at.strftime('%Y-%m-%d %H:%M') if user.updated_at else '未知'
            })
        
        user_df = pd.DataFrame(user_data)
        
        # 使用 st.dataframe 显示数据
        st.dataframe(
            user_df,
            column_config={
                'ID': st.column_config.NumberColumn('ID', width='small'),
                '用户名': st.column_config.TextColumn('用户名', width='small'),
                '真实姓名': st.column_config.TextColumn('真实姓名', width='small'),
                '电话': st.column_config.TextColumn('电话', width='medium'),
                '角色': st.column_config.SelectboxColumn(
                    '角色',
                    options=['管理员', '操作员'],
                    width='small'
                ),
                '状态': st.column_config.SelectboxColumn(
                    '状态',
                    options=['活跃', '禁用'],
                    width='small'
                ),
                '创建时间': st.column_config.TextColumn('创建时间', width='medium'),
                '最后更新': st.column_config.TextColumn('最后更新', width='medium')
            },
            use_container_width=True,
            hide_index=True
        )
        
        # 显示统计信息
        st.markdown("---")
        st.subheader("📊 统计信息")
        
        total_count = len(users)
        admin_count = len([u for u in users if u.role == 'admin'])
        operator_count = len([u for u in users if u.role == 'operator'])
        active_count = len([u for u in users if u.is_active])
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("用户总数", total_count)
        with col2:
            st.metric("管理员", admin_count)
        with col3:
            st.metric("操作员", operator_count)
        with col4:
            st.metric("活跃用户", active_count)
    else:
        st.info("暂无符合条件的用户记录")

elif operation == "添加用户":
    st.subheader("➕ 添加新用户")
    
    with st.form("add_user_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            username = st.text_input("用户名 *", placeholder="请输入用户名")
            password = st.text_input("密码 *", type="password", placeholder="请输入密码")
            confirm_password = st.text_input("确认密码 *", type="password", placeholder="请再次输入密码")
        
        with col2:
            real_name = st.text_input("真实姓名", placeholder="请输入真实姓名")
            phone = st.text_input("联系电话", placeholder="请输入联系电话")
            role = st.selectbox("角色", ["操作员", "管理员"])
            is_active = st.checkbox("是否活跃", value=True)
        
        submit_button = st.form_submit_button("添加用户", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not username or not password or not confirm_password:
                st.error("请填写所有必填字段（带 * 的字段）")
            elif password != confirm_password:
                st.error("两次输入的密码不一致")
            else:
                # 检查是否已存在相同的用户名
                existing_user = db.query(User).filter(
                    User.username == username
                ).first()
                
                if existing_user:
                    st.error(f"用户名已存在：{username}")
                else:
                    # 创建新用户
                    new_user = User(
                        username=username,
                        password=password,
                        real_name=real_name,
                        phone=phone,
                        role='admin' if role == '管理员' else 'operator',
                        is_active=is_active
                    )
                    
                    try:
                        db.add(new_user)
                        db.commit()
                        st.success(f"用户添加成功：{username}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"添加失败：{e}")

elif operation == "编辑用户":
    st.subheader("✏️ 编辑用户信息")
    
    # 选择要编辑的用户
    all_users = db.query(User).order_by(User.username).all()
    
    if all_users:
        # 创建用户选择列表
        user_options = [
            f"{u.id} - {u.username} ({'管理员' if u.role == 'admin' else '操作员'})" 
            for u in all_users
        ]
        
        selected_user_option = st.selectbox(
            "选择要编辑的用户",
            user_options,
            index=0
        )
        
        # 解析选择的用户ID
        selected_user_id = int(selected_user_option.split(" - ")[0])
        selected_user = db.query(User).filter(User.id == selected_user_id).first()
        
        if selected_user:
            # 检查是否编辑自己
            is_self = selected_user.id == current_user.id
            
            with st.form("edit_user_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    username = st.text_input(
                        "用户名 *",
                        value=selected_user.username,
                        placeholder="请输入用户名",
                        disabled=True if is_self else False
                    )
                    real_name = st.text_input(
                        "真实姓名",
                        value=selected_user.real_name or "",
                        placeholder="请输入真实姓名"
                    )
                    phone = st.text_input(
                        "联系电话",
                        value=selected_user.phone or "",
                        placeholder="请输入联系电话"
                    )
                
                with col2:
                    # 只有管理员可以修改角色，且不能修改自己的角色
                    role_options = ["操作员", "管理员"]
                    current_role = "管理员" if selected_user.role == 'admin' else "操作员"
                    current_role_index = role_options.index(current_role)
                    
                    role = st.selectbox(
                        "角色",
                        role_options,
                        index=current_role_index,
                        disabled=is_self
                    )
                    
                    # 只有管理员可以修改状态，且不能禁用自己
                    is_active = st.checkbox(
                        "是否活跃",
                        value=selected_user.is_active,
                        disabled=is_self
                    )
                    
                    st.markdown("#### 密码重置")
                    reset_password = st.checkbox("重置密码")
                    new_password = None
                    if reset_password:
                        new_password = st.text_input("新密码", type="password", placeholder="请输入新密码")
                
                submit_button = st.form_submit_button("保存修改", use_container_width=True)
                
                if submit_button:
                    # 验证必填字段
                    if not username:
                        st.error("请填写用户名")
                    else:
                        # 检查是否已存在相同的用户名（排除当前用户）
                        existing_user = db.query(User).filter(
                            User.username == username,
                            User.id != selected_user_id
                        ).first()
                        
                        if existing_user:
                            st.error(f"用户名已存在：{username}")
                        else:
                            # 更新用户信息
                            selected_user.username = username
                            selected_user.real_name = real_name
                            selected_user.phone = phone
                            
                            # 只有管理员可以修改角色和状态
                            if not is_self:
                                selected_user.role = 'admin' if role == '管理员' else 'operator'
                                selected_user.is_active = is_active
                            
                            # 重置密码
                            if reset_password and new_password:
                                selected_user.password = new_password
                            
                            selected_user.updated_at = datetime.now()
                            
                            try:
                                db.commit()
                                st.success(f"用户信息更新成功：{username}")
                            except Exception as e:
                                db.rollback()
                                st.error(f"更新失败：{e}")
    else:
        st.info("暂无用户记录可编辑")

elif operation == "删除用户":
    st.subheader("🗑️ 删除用户")
    st.warning("⚠️ 删除操作不可恢复，请谨慎操作！")
    
    # 选择要删除的用户
    all_users = db.query(User).filter(User.id != current_user.id).order_by(User.username).all()
    
    if all_users:
        # 创建用户选择列表
        user_options = [
            f"{u.id} - {u.username} ({'管理员' if u.role == 'admin' else '操作员'})" 
            for u in all_users
        ]
        
        selected_user_option = st.selectbox(
            "选择要删除的用户",
            user_options,
            index=0
        )
        
        # 解析选择的用户ID
        selected_user_id = int(selected_user_option.split(" - ")[0])
        selected_user = db.query(User).filter(User.id == selected_user_id).first()
        
        if selected_user:
            # 显示用户信息
            st.markdown("### 用户信息")
            st.write(f"**用户名：** {selected_user.username}")
            st.write(f"**真实姓名：** {selected_user.real_name or '未填写'}")
            st.write(f"**电话：** {selected_user.phone or '未填写'}")
            st.write(f"**角色：** {'管理员' if selected_user.role == 'admin' else '操作员'}")
            st.write(f"**状态：** {'活跃' if selected_user.is_active else '禁用'}")
            
            # 检查是否有关联数据
            # 这里可以添加检查用户是否有关联的报修记录等
            
            # 确认删除
            confirm_delete = st.checkbox("我确认要删除该用户")
            
            if st.button("删除用户", use_container_width=True, type="primary"):
                if not confirm_delete:
                    st.error("请先确认删除操作")
                else:
                    try:
                        # 删除用户
                        db.delete(selected_user)
                        db.commit()
                        
                        st.success(f"用户删除成功：{selected_user.username}")
                    except Exception as e:
                        db.rollback()
                        st.error(f"删除失败：{e}")
    else:
        st.info("暂无其他用户记录可删除（不能删除自己）")

elif operation == "修改密码":
    st.subheader("🔐 修改密码")
    
    with st.form("change_password_form"):
        st.markdown(f"### 当前用户：{current_user.username}")
        
        current_password = st.text_input("当前密码 *", type="password", placeholder="请输入当前密码")
        new_password = st.text_input("新密码 *", type="password", placeholder="请输入新密码")
        confirm_new_password = st.text_input("确认新密码 *", type="password", placeholder="请再次输入新密码")
        
        submit_button = st.form_submit_button("修改密码", use_container_width=True)
        
        if submit_button:
            # 验证必填字段
            if not current_password or not new_password or not confirm_new_password:
                st.error("请填写所有必填字段（带 * 的字段）")
            elif new_password != confirm_new_password:
                st.error("两次输入的新密码不一致")
            elif current_password != current_user.password:
                st.error("当前密码不正确")
            else:
                # 更新密码
                current_user.password = new_password
                current_user.updated_at = datetime.now()
                
                try:
                    db.commit()
                    st.success("密码修改成功！")
                except Exception as e:
                    db.rollback()
                    st.error(f"修改失败：{e}")
