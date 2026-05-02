from datetime import datetime, timedelta
from config import engine, Base, SessionLocal
from models import User, House, Owner, Payment, Repair, ParkingSpace

# 创建所有表
def create_tables():
    Base.metadata.create_all(bind=engine)
    print("数据库表创建成功！")

# 插入示例数据
def insert_sample_data():
    db = SessionLocal()
    try:
        # 检查是否已经有数据
        if db.query(User).count() > 0:
            print("数据库中已存在数据，跳过插入示例数据。")
            return
        
        # 创建管理员用户
        admin_user = User(
            username='admin',
            password='admin123',  # 实际应用中应该加密
            role='admin',
            real_name='系统管理员',
            phone='13800138000'
        )
        db.add(admin_user)
        
        # 创建操作员用户
        operator_user = User(
            username='operator',
            password='operator123',
            role='operator',
            real_name='张操作员',
            phone='13800138001'
        )
        db.add(operator_user)
        
        # 创建房屋数据
        houses = []
        for building in range(1, 4):  # 3栋楼
            for unit in range(1, 3):  # 每栋2个单元
                for floor in range(1, 6):  # 每单元5层
                    for room in range(1, 3):  # 每层2户
                        house = House(
                            building=f'{building}栋',
                            unit=f'{unit}单元',
                            room_number=f'{floor}0{room}',
                            area=80 + (room * 10),  # 80-100平米
                            status='已入住' if (building + unit + floor + room) % 3 != 0 else '空置',
                            floor=floor,
                            house_type='两室一厅' if room == 1 else '三室一厅'
                        )
                        houses.append(house)
                        db.add(house)
        
        db.commit()
        
        # 创建业主数据
        owners = []
        for i, house in enumerate(houses[:20]):  # 为前20户创建业主
            owner = Owner(
                house_id=house.id,
                name=f'业主{i+1}',
                phone=f'138{10000000 + i}',
                id_card=f'1101011990{str(i+1).zfill(4)}',
                move_in_date=datetime.now() - timedelta(days=365 * (i % 3 + 1)),
                owner_type='业主' if i % 2 == 0 else '租户',
                is_primary=True
            )
            owners.append(owner)
            db.add(owner)
        
        db.commit()
        
        # 创建缴费数据
        payment_types = ['物业费', '水费', '电费']
        for house in houses[:15]:  # 为前15户创建缴费记录
            for i, payment_type in enumerate(payment_types):
                for month_offset in range(3):  # 最近3个月
                    billing_month = (datetime.now() - timedelta(days=30 * month_offset)).strftime('%Y-%m')
                    amount = 200 + (i * 50) - (month_offset * 10)  # 不同类型不同金额
                    status = '已缴费' if month_offset < 2 else '待缴费'
                    
                    # 找到对应的业主
                    owner = db.query(Owner).filter(Owner.house_id == house.id).first()
                    
                    payment = Payment(
                        house_id=house.id,
                        owner_id=owner.id if owner else None,
                        payment_type=payment_type,
                        billing_month=billing_month,
                        amount=amount,
                        status=status,
                        paid_at=datetime.now() - timedelta(days=30 * month_offset) if status == '已缴费' else None,
                        payment_method='微信' if status == '已缴费' else None
                    )
                    db.add(payment)
        
        db.commit()
        
        # 创建报修数据
        repair_types = ['水电维修', '管道疏通', '门窗维修', '家电维修', '其他']
        urgencies = ['一般', '紧急', '非常紧急']
        statuses = ['待处理', '处理中', '已完成']
        
        for i in range(10):
            house = houses[i % 10]
            owner = db.query(Owner).filter(Owner.house_id == house.id).first()
            
            repair = Repair(
                house_id=house.id,
                repair_date=datetime.now() - timedelta(days=i),
                reporter_name=owner.name if owner else f'报修人{i+1}',
                reporter_phone=owner.phone if owner else f'138{10000000 + i}',
                repair_type=repair_types[i % len(repair_types)],
                description=f'这是第{i+1}个报修问题的描述，需要进行{repair_types[i % len(repair_types)]}服务。',
                urgency=urgencies[i % len(urgencies)],
                status=statuses[i % len(statuses)],
                assigned_to=operator_user.id if i % 2 == 0 else None,
                created_by=admin_user.id,
                result=f'已完成维修，问题已解决。' if statuses[i % len(statuses)] == '已完成' else None,
                cost=50 + (i * 10) if statuses[i % len(statuses)] == '已完成' else 0.0
            )
            
            # 设置处理时间
            if repair.status == '处理中':
                repair.start_time = datetime.now() - timedelta(days=i, hours=2)
            elif repair.status == '已完成':
                repair.start_time = datetime.now() - timedelta(days=i, hours=4)
                repair.complete_time = datetime.now() - timedelta(days=i, hours=1)
            
            db.add(repair)
        
        db.commit()
        
        # 创建车位数据
        for i in range(20):
            space = ParkingSpace(
                space_number=f'P{str(i+1).zfill(3)}',
                location=f'地下一层{i//5 + 1}区',
                space_type='标准车位',
                status='已使用' if i < 12 else '空置',
                house_id=houses[i].id if i < 12 else None,
                owner_name=f'车位业主{i+1}' if i < 12 else None,
                owner_phone=f'138{10000000 + i}' if i < 12 else None,
                license_plate=f'京A{str(10000 + i).zfill(5)}' if i < 12 else None,
                monthly_fee=300.0,
                start_date=datetime.now() - timedelta(days=365) if i < 12 else None
            )
            db.add(space)
        
        db.commit()
        
        print("示例数据插入成功！")
        print("\n默认登录信息：")
        print("管理员账号：admin / 密码：admin123")
        print("操作员账号：operator / 密码：operator123")
        
    except Exception as e:
        db.rollback()
        print(f"插入数据时发生错误：{e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    print("开始初始化数据库...")
    create_tables()
    insert_sample_data()
    print("\n数据库初始化完成！")
