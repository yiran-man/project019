from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from config import Base

# 用户账号表
class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # admin, operator
    real_name = Column(String(50))
    phone = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_active = Column(Boolean, default=True)
    
    # 关系
    created_repairs = relationship('Repair', back_populates='creator', foreign_keys='Repair.created_by')
    assigned_repairs = relationship('Repair', back_populates='assigned_worker', foreign_keys='Repair.assigned_to')

# 房屋信息表
class House(Base):
    __tablename__ = 'houses'
    
    id = Column(Integer, primary_key=True, index=True)
    building = Column(String(10), nullable=False, index=True)  # 楼栋
    unit = Column(String(10), nullable=False, index=True)  # 单元
    room_number = Column(String(10), nullable=False, index=True)  # 房号
    area = Column(Float, nullable=False)  # 面积
    status = Column(String(20), default='空置')  # 状态：空置、已入住、已出租
    floor = Column(Integer)  # 楼层
    house_type = Column(String(20))  # 户型：一室一厅、两室一厅等
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    owners = relationship('Owner', back_populates='house')
    payments = relationship('Payment', back_populates='house')
    repairs = relationship('Repair', back_populates='house')
    parking_spaces = relationship('ParkingSpace', back_populates='house')
    
    # 复合唯一约束：楼栋 + 单元 + 房号 唯一
    __table_args__ = (
        {'sqlite_autoincrement': True},
    )

# 业主/住户信息表
class Owner(Base):
    __tablename__ = 'owners'
    
    id = Column(Integer, primary_key=True, index=True)
    house_id = Column(Integer, ForeignKey('houses.id'), nullable=False, index=True)  # 关联房屋
    name = Column(String(50), nullable=False, index=True)  # 姓名
    phone = Column(String(20), nullable=False)  # 联系电话
    id_card = Column(String(18))  # 身份证号
    move_in_date = Column(DateTime)  # 入住时间
    owner_type = Column(String(20), default='业主')  # 业主类型：业主、租户
    is_primary = Column(Boolean, default=True)  # 是否主要联系人
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_active = Column(Boolean, default=True)
    
    # 关系
    house = relationship('House', back_populates='owners')
    payments = relationship('Payment', back_populates='owner')

# 缴费记录表
class Payment(Base):
    __tablename__ = 'payments'
    
    id = Column(Integer, primary_key=True, index=True)
    house_id = Column(Integer, ForeignKey('houses.id'), nullable=False, index=True)  # 关联房屋
    owner_id = Column(Integer, ForeignKey('owners.id'), nullable=True, index=True)  # 关联业主
    payment_type = Column(String(20), nullable=False, index=True)  # 缴费类型：物业费、水费、电费
    billing_month = Column(String(7), nullable=False, index=True)  # 账单月份：YYYY-MM
    amount = Column(Float, nullable=False)  # 金额
    status = Column(String(20), default='待缴费', index=True)  # 状态：待缴费、已缴费、已逾期
    paid_at = Column(DateTime, nullable=True)  # 缴费时间
    payment_method = Column(String(20))  # 缴费方式：现金、微信、支付宝、银行转账
    remark = Column(String(200))  # 备注
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    house = relationship('House', back_populates='payments')
    owner = relationship('Owner', back_populates='payments')

# 报修记录表
class Repair(Base):
    __tablename__ = 'repairs'
    
    id = Column(Integer, primary_key=True, index=True)
    house_id = Column(Integer, ForeignKey('houses.id'), nullable=False, index=True)  # 关联房屋
    repair_date = Column(DateTime, default=datetime.now, index=True)  # 报修日期
    reporter_name = Column(String(50), nullable=False)  # 报修人
    reporter_phone = Column(String(20), nullable=False)  # 联系电话
    repair_type = Column(String(50), nullable=False, index=True)  # 报修类型
    description = Column(String(500), nullable=False)  # 问题描述
    urgency = Column(String(20), default='一般', index=True)  # 紧急程度：一般、紧急、非常紧急
    status = Column(String(20), default='待处理', index=True)  # 状态：待处理、处理中、已完成
    assigned_to = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)  # 分配维修人员
    created_by = Column(Integer, ForeignKey('users.id'), nullable=True)  # 创建人
    start_time = Column(DateTime, nullable=True)  # 开始处理时间
    complete_time = Column(DateTime, nullable=True)  # 完成时间
    result = Column(String(500))  # 处理结果
    cost = Column(Float, default=0.0)  # 维修费用
    remark = Column(String(200))  # 备注
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    house = relationship('House', back_populates='repairs')
    assigned_worker = relationship('User', back_populates='assigned_repairs', foreign_keys=[assigned_to])
    creator = relationship('User', back_populates='created_repairs', foreign_keys=[created_by])

# 车位信息表
class ParkingSpace(Base):
    __tablename__ = 'parking_spaces'
    
    id = Column(Integer, primary_key=True, index=True)
    space_number = Column(String(20), unique=True, nullable=False, index=True)  # 车位编号
    location = Column(String(100))  # 车位位置
    space_type = Column(String(20), default='标准车位')  # 车位类型：标准车位、小型车位、大型车位
    status = Column(String(20), default='空置', index=True)  # 状态：空置、已使用、已出售、已出租
    house_id = Column(Integer, ForeignKey('houses.id'), nullable=True, index=True)  # 关联房屋
    owner_name = Column(String(50))  # 车主姓名
    owner_phone = Column(String(20))  # 车主电话
    license_plate = Column(String(20))  # 车牌号
    monthly_fee = Column(Float, default=0.0)  # 月费
    start_date = Column(DateTime, nullable=True)  # 开始使用日期
    end_date = Column(DateTime, nullable=True)  # 结束日期
    remark = Column(String(200))  # 备注
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    house = relationship('House', back_populates='parking_spaces')
