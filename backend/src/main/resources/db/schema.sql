-- 手动初始化 / 重置脚本。再次执行将重建下列九张项目表。
CREATE DATABASE IF NOT EXISTS lab_reserve_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lab_reserve_db;
SET NAMES utf8mb4;
SET time_zone = '+08:00';

DROP TABLE IF EXISTS repair_timeline, repair_ticket, reservation, lab_schedule_block,
    time_slot, lab_layout_edition, device, laboratory, sys_user;

CREATE TABLE sys_user (
    id VARCHAR(64) PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash CHAR(60) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    name VARCHAR(80) NOT NULL,
    affiliation VARCHAR(120) NOT NULL,
    role ENUM('STUDENT','ADMIN') NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    token_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin UNIQUE,
    token_expires_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE laboratory (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    building VARCHAR(100) NOT NULL,
    room VARCHAR(40) NOT NULL,
    description TEXT NOT NULL,
    open_hours VARCHAR(160) NOT NULL,
    manager_name VARCHAR(80) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE lab_layout_edition (
    laboratory_id VARCHAR(64) PRIMARY KEY,
    revision INT NOT NULL DEFAULT 0,
    published_json JSON NOT NULL,
    draft_json JSON,
    FOREIGN KEY (laboratory_id) REFERENCES laboratory(id)
) ENGINE=InnoDB;

CREATE TABLE device (
    id VARCHAR(64) PRIMARY KEY,
    laboratory_id VARCHAR(64) NOT NULL,
    code VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(80) NOT NULL,
    model VARCHAR(120) NOT NULL,
    model_kind VARCHAR(40) NOT NULL,
    description TEXT NOT NULL,
    specifications_json JSON NOT NULL,
    instructions_json JSON NOT NULL,
    status ENUM('AVAILABLE','MAINTENANCE','DISABLED') NOT NULL,
    status_note VARCHAR(255),
    `stored` BOOLEAN NOT NULL DEFAULT FALSE,
    location_label VARCHAR(160),
    pos_x DOUBLE NOT NULL,
    pos_y DOUBLE NOT NULL,
    pos_z DOUBLE NOT NULL,
    rotation_y DOUBLE NOT NULL,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (laboratory_id) REFERENCES laboratory(id)
) ENGINE=InnoDB;

CREATE TABLE time_slot (
    id VARCHAR(64) PRIMARY KEY,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL
) ENGINE=InnoDB;

CREATE TABLE lab_schedule_block (
    laboratory_id VARCHAR(64) NOT NULL,
    booking_date DATE NOT NULL,
    slot_id VARCHAR(64) NOT NULL,
    reason VARCHAR(255) NOT NULL,
    PRIMARY KEY (laboratory_id, booking_date, slot_id),
    FOREIGN KEY (laboratory_id) REFERENCES laboratory(id),
    FOREIGN KEY (slot_id) REFERENCES time_slot(id)
) ENGINE=InnoDB;

CREATE TABLE reservation (
    id VARCHAR(64) PRIMARY KEY,
    applicant_id VARCHAR(64) NOT NULL,
    device_id VARCHAR(64) NOT NULL,
    booking_date DATE NOT NULL,
    slot_id VARCHAR(64) NOT NULL,
    purpose VARCHAR(500) NOT NULL,
    status ENUM('PENDING','APPROVED','IN_USE','COMPLETED','CANCELLED','REJECTED','EXPIRED') NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewer_id VARCHAR(64),
    review_note VARCHAR(500),
    checked_in_at DATETIME,
    cancel_reason VARCHAR(500),
    INDEX idx_res_device_slot (device_id, booking_date, slot_id, status),
    INDEX idx_res_user_slot (applicant_id, booking_date, slot_id, status),
    FOREIGN KEY (device_id) REFERENCES device(id),
    FOREIGN KEY (applicant_id) REFERENCES sys_user(id),
    FOREIGN KEY (reviewer_id) REFERENCES sys_user(id),
    FOREIGN KEY (slot_id) REFERENCES time_slot(id)
) ENGINE=InnoDB;

CREATE TABLE repair_ticket (
    id VARCHAR(64) PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    reporter_id VARCHAR(64) NOT NULL,
    title VARCHAR(160) NOT NULL,
    description TEXT NOT NULL,
    severity ENUM('LOW','MEDIUM','HIGH') NOT NULL,
    status ENUM('OPEN','IN_PROGRESS','RESOLVED','CLOSED') NOT NULL,
    attachments_json JSON NOT NULL,
    affected_reservation_ids JSON NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    FOREIGN KEY (device_id) REFERENCES device(id),
    FOREIGN KEY (reporter_id) REFERENCES sys_user(id)
) ENGINE=InnoDB;

CREATE TABLE repair_timeline (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    ticket_id VARCHAR(64) NOT NULL,
    event_at DATETIME NOT NULL,
    label VARCHAR(100) NOT NULL,
    note VARCHAR(500),
    INDEX idx_ticket_events (ticket_id, event_at),
    FOREIGN KEY (ticket_id) REFERENCES repair_ticket(id)
) ENGINE=InnoDB;

-- 在一次导入中使用同一个上海日期基准，保留样例记录之间的时间间隔。
SET @today = CURRENT_DATE();
START TRANSACTION;

INSERT INTO sys_user (id, username, name, affiliation, role, password_hash) VALUES
    ('stu-demo-01', 'student', '林晓舟', '机械工程学院 · 演示学生', 'STUDENT', '$2a$10$azJyq8yZMDP3ytebTMqRx.DsAHIj52ujuOj5q3VJyFQ6ZV.Aw8CdC'),
    ('adm-demo-01', 'admin', '周老师', '实验教学中心 · 演示管理员', 'ADMIN', '$2a$10$5DDR9QevCKqNXNc.yPAvY.9Qe1Re1uPmZwQbNe8qNroavPtFBWbdS'),
    ('stu-demo-02', 'student02', '王一凡', '实验教学中心', 'STUDENT', '$2a$10$TgadtFjkcBpJTaWDsimW0e1whAhfqEQ1WI4z0EJu9DOA98.UCtPAS'),
    ('stu-demo-03', 'student03', '陈思远', '实验教学中心', 'STUDENT', '$2a$10$LqqbstPW7cceb36RbhAmjOT7qaDWuSsToP3doU5fF4ANawuh4csNa'),
    ('stu-demo-04', 'student04', '赵可欣', '实验教学中心', 'STUDENT', '$2a$10$rs.4Xs/Pe2N4vbtwSv/ydeu/TH4P3dkVG9NLdpaMsBxlXrV0JNQ2O'),
    ('stu-demo-05', 'student05', '何嘉言', '实验教学中心', 'STUDENT', '$2a$10$VVfvVdf3V8rTySrjfZ4Fje4zmBOGVYl/AYCF9h3DY7/iDWImxtoVy'),
    ('stu-demo-06', 'student06', '孙若溪', '实验教学中心', 'STUDENT', '$2a$10$SbKEvJWZZmVpNER7BcXGuOVQ8UbbECN1M9eak2A7oUizS56NHNM2W'),
    ('stu-demo-07', 'student07', '唐亦衡', '实验教学中心', 'STUDENT', '$2a$10$bISUxsMuCyKUQ3VJyFiAnOLqbhmn0Cde9D6DoqKgP/MS46r6UFyvq'),
    ('stu-demo-08', 'student08', '宋知夏', '实验教学中心', 'STUDENT', '$2a$10$omyMaaCn/AoMkHqKyNRxd.hgEGju7BQXOBGNJxezmmxr4edWayyhi'),
    ('stu-demo-09', 'student09', '许明川', '实验教学中心', 'STUDENT', '$2a$10$sCYtzTzOZOGXj3n87BMkXeVbXzbozbSlAdAEYN7YqpdXz96/862/6'),
    ('stu-demo-10', 'student10', '林一诺', '实验教学中心', 'STUDENT', '$2a$10$F1IWOh9KhMcVtkTQAY/jhOLXGIsUse0tEQaxGq7MuAFevdH0jCoAC');

INSERT INTO laboratory (id, name, building, room, description, open_hours, manager_name) VALUES
    ('lab-a201', '智能制造实验室', '工程训练中心', 'A201', '面向课程设计与创新项目的快速成型空间，配备增材制造、激光加工、三维扫描与仿真工作站。', '周一至周日 08:00–21:00（12:00–14:00 午间关闭）', '周老师'),
    ('lab-b302', '电子创新实验室', '信息楼', 'B302', '电路调试与嵌入式开发实验室，提供示波器、信号源、电源、焊接工位与 EDA 工作站。', '周一至周日 08:00–21:00（12:00–14:00 午间关闭）', '周老师');

INSERT INTO time_slot (id, start_time, end_time) VALUES
    ('slot-1', '08:00', '10:00'),
    ('slot-2', '10:00', '12:00'),
    ('slot-3', '14:00', '16:00'),
    ('slot-4', '16:00', '18:00'),
    ('slot-5', '19:00', '21:00');

INSERT INTO device (id, laboratory_id, code, name, category, model, model_kind, description, specifications_json, instructions_json, status, status_note, location_label, pos_x, pos_y, pos_z, rotation_y) VALUES
    ('dev-a201-p01', 'lab-a201', 'A201-PR-01', 'FDM 3D 打印机 1 号', '增材制造', 'Forma FX-300（演示型号）', 'PRINTER', '熔融沉积成型打印机，适合结构件、外壳和装配验证样件的快速打样。', '[{"label":"成型尺寸","value":"300 × 300 × 320 mm"},{"label":"层厚","value":"0.08–0.32 mm"},{"label":"支持材料","value":"PLA / PETG / TPU"},{"label":"喷嘴","value":"0.4 mm（可换 0.6 mm）"}]', '["首次使用需完成实验室安全培训。","打印前确认平台已清洁并完成自动调平。","超过 4 小时的打印任务请分时段预约。","使用结束后取下模型并清理废料盒。"]', 'AVAILABLE', NULL, 'A201 · 北侧成型台 1 号位', -4.4, 0.9, -3.45, 0),
    ('dev-a201-p02', 'lab-a201', 'A201-PR-02', 'FDM 3D 打印机 2 号', '增材制造', 'Forma FX-300（演示型号）', 'PRINTER', '与 1 号机同型号，适合并行打印同一项目的不同零件。', '[{"label":"成型尺寸","value":"300 × 300 × 320 mm"},{"label":"层厚","value":"0.08–0.32 mm"},{"label":"支持材料","value":"PLA / PETG"},{"label":"喷嘴","value":"0.4 mm"}]', '["首次使用需完成实验室安全培训。","打印前确认平台已清洁并完成自动调平。","使用结束后取下模型并清理废料盒。"]', 'AVAILABLE', NULL, 'A201 · 北侧成型台 2 号位', -2.9, 0.9, -3.45, 0),
    ('dev-a201-p03', 'lab-a201', 'A201-PR-03', '光固化 3D 打印机', '增材制造', 'Lumen R8（演示型号）', 'RESIN_PRINTER', '高精度光固化打印机，适合细节丰富的小尺寸零件与外观模型。', '[{"label":"成型尺寸","value":"218 × 123 × 260 mm"},{"label":"XY 精度","value":"28 µm"},{"label":"材料","value":"标准光敏树脂"}]', '["操作树脂时须佩戴丁腈手套与护目镜。","打印件需在清洗固化站完成后处理。"]', 'MAINTENANCE', '成型平台无法归零，已确认维修，等待备件。', 'A201 · 北侧成型台 3 号位', -1.4, 0.9, -3.45, 0),
    ('dev-a201-l01', 'lab-a201', 'A201-LC-01', '激光切割机', '激光加工', 'Beamline C6040（演示型号）', 'LASER_CUTTER', 'CO₂ 激光切割雕刻机，用于亚克力、椴木板等板材的切割与雕刻。', '[{"label":"工作幅面","value":"600 × 400 mm"},{"label":"激光功率","value":"60 W"},{"label":"可加工材料","value":"亚克力 / 椴木板 / 纸板"}]', '["禁止加工 PVC 等含氯材料。","加工全程不得离开设备。","开机前确认排风系统已启动。"]', 'AVAILABLE', NULL, 'A201 · 北侧加工区', 2, 0, -3.3, 0),
    ('dev-a201-c01', 'lab-a201', 'A201-CN-01', '桌面数控铣床', '数控加工', 'Mill D3（演示型号）', 'CNC', '三轴桌面铣床，用于铝合金、工程塑料小零件的精加工。', '[{"label":"行程","value":"300 × 180 × 90 mm"},{"label":"主轴转速","value":"最高 24000 rpm"},{"label":"材料","value":"6061 铝 / POM / 亚克力"}]', '["须在管理员陪同下完成首次操作。","加工前确认工件夹紧并关闭防护罩。"]', 'AVAILABLE', NULL, 'A201 · 东北角加工台', 4.6, 0.9, -3.45, 0),
    ('dev-a201-w01', 'lab-a201', 'A201-WS-01', '图形工作站 1 号', '计算工作站', 'Atlas P5（演示配置）', 'WORKSTATION', '用于三维建模、切片与结构仿真的高性能工作站。', '[{"label":"处理器","value":"16 核 / 3.8 GHz"},{"label":"显卡","value":"专业图形卡 16 GB"},{"label":"内存","value":"64 GB"},{"label":"软件","value":"CAD / 切片 / 有限元（教学授权）"}]', '["个人文件请保存到网盘，本机每日清理。","禁止安装未授权软件。"]', 'AVAILABLE', NULL, 'A201 · 中部计算区 1 号座', -4.1, 0.75, 0.2, 0),
    ('dev-a201-w02', 'lab-a201', 'A201-WS-02', '图形工作站 2 号', '计算工作站', 'Atlas P5（演示配置）', 'WORKSTATION', '用于三维建模、切片与结构仿真的高性能工作站。', '[{"label":"处理器","value":"16 核 / 3.8 GHz"},{"label":"显卡","value":"专业图形卡 16 GB"},{"label":"内存","value":"64 GB"}]', '["个人文件请保存到网盘，本机每日清理。","禁止安装未授权软件。"]', 'AVAILABLE', NULL, 'A201 · 中部计算区 2 号座', -2.5, 0.75, 0.2, 0),
    ('dev-a201-w03', 'lab-a201', 'A201-WS-03', '图形工作站 3 号', '计算工作站', 'Atlas P3（演示配置）', 'WORKSTATION', '早期配置工作站。', '[{"label":"处理器","value":"8 核 / 3.2 GHz"},{"label":"内存","value":"32 GB"}]', '["设备停用期间不接受预约。"]', 'DISABLED', '主板故障，已停用，待报废评估。', 'A201 · 中部计算区 3 号座', -0.9, 0.75, 0.2, 0),
    ('dev-a201-s01', 'lab-a201', 'A201-SC-01', '三维扫描仪', '测量扫描', 'Optis S2（演示型号）', 'SCANNER', '结构光三维扫描仪，配合转台用于逆向建模与尺寸检测。', '[{"label":"精度","value":"0.05 mm"},{"label":"单幅范围","value":"200 × 150 mm"},{"label":"输出格式","value":"STL / OBJ / PLY"}]', '["反光或透明物体需先喷涂显像剂。","扫描完成后将标定板放回收纳盒。"]', 'AVAILABLE', NULL, 'A201 · 东侧扫描台', 3.4, 0.75, 0.5, -0.3),
    ('dev-b302-o01', 'lab-b302', 'B302-OS-01', '数字示波器 1 号', '测量仪器', 'Wavelab 2204（演示型号）', 'OSCILLOSCOPE', '四通道数字存储示波器，适合电机驱动、电源纹波与通信时序的调试。', '[{"label":"带宽","value":"200 MHz"},{"label":"通道","value":"4 模拟通道"},{"label":"采样率","value":"2 GSa/s"},{"label":"存储深度","value":"50 Mpts"}]', '["测量高压电路须使用差分探头。","使用后将探头收回探头架。"]', 'AVAILABLE', NULL, 'B302 · 北侧测量台 1 号位', -4.1, 0.9, -2.95, 0),
    ('dev-b302-g01', 'lab-b302', 'B302-SG-01', '函数信号发生器', '测量仪器', 'Signa F80（演示型号）', 'SIGNAL_GENERATOR', '双通道任意波形发生器，提供正弦、方波、脉冲及调制信号。', '[{"label":"频率范围","value":"1 µHz – 80 MHz"},{"label":"通道","value":"2"},{"label":"输出幅度","value":"1 mVpp – 10 Vpp"}]', '["输出端禁止短路。","使用后将输出关闭再断电。"]', 'AVAILABLE', NULL, 'B302 · 北侧测量台 2 号位', -2.9, 0.9, -2.95, 0),
    ('dev-b302-u01', 'lab-b302', 'B302-PS-01', '可编程直流电源', '电源设备', 'Volta 3303（演示型号）', 'POWER_SUPPLY', '三路输出线性直流电源，适合为开发板和模拟电路供电。', '[{"label":"输出","value":"2 × 30 V / 3 A + 5 V / 3 A"},{"label":"纹波","value":"≤ 1 mVrms"}]', '["上电前确认限流值。","更换接线前先关闭输出。"]', 'AVAILABLE', NULL, 'B302 · 北侧测量台 3 号位', -1.8, 0.9, -2.95, 0),
    ('dev-b302-o02', 'lab-b302', 'B302-OS-02', '数字示波器 2 号', '测量仪器', 'Wavelab 1104（演示型号）', 'OSCILLOSCOPE', '四通道数字示波器，适合课程实验与常规信号观测。', '[{"label":"带宽","value":"100 MHz"},{"label":"通道","value":"4 模拟通道"},{"label":"采样率","value":"1 GSa/s"}]', '["测量高压电路须使用差分探头。","使用后将探头收回探头架。"]', 'AVAILABLE', NULL, 'B302 · 北侧测量台 4 号位', -0.2, 0.9, -2.95, 0),
    ('dev-b302-a01', 'lab-b302', 'B302-LA-01', '逻辑分析仪', '测量仪器', 'Probe L32（演示型号）', 'LOGIC_ANALYZER', '32 通道逻辑分析仪，支持 I²C、SPI、UART、CAN 等协议解码。', '[{"label":"通道","value":"32"},{"label":"采样率","value":"500 MSa/s"},{"label":"协议解码","value":"I²C / SPI / UART / CAN"}]', '["连接被测板前确认共地。","输入电压不得超过 ±25 V。"]', 'AVAILABLE', NULL, 'B302 · 北侧测量台 5 号位', 1.1, 0.9, -2.95, 0),
    ('dev-b302-s01', 'lab-b302', 'B302-SD-01', '焊接工作台 1 号', '焊接工位', 'Solder S90 工位（演示配置）', 'SOLDERING', '恒温焊台配烟雾净化器与放大镜灯，适合贴片与插件焊接。', '[{"label":"温度范围","value":"200–480 ℃"},{"label":"功率","value":"90 W"},{"label":"配套","value":"烟雾净化器 / 放大镜灯 / 防静电垫"}]', '["焊接时开启烟雾净化器。","离开工位前将烙铁放回支架并关闭电源。","佩戴防静电手环。"]', 'AVAILABLE', NULL, 'B302 · 中部焊接区 1 号位', -3.4, 0.9, 0.75, 0),
    ('dev-b302-s02', 'lab-b302', 'B302-SD-02', '焊接工作台 2 号', '焊接工位', 'Solder S90 工位（演示配置）', 'SOLDERING', '恒温焊台配烟雾净化器与放大镜灯。', '[{"label":"温度范围","value":"200–480 ℃"},{"label":"功率","value":"90 W"}]', '["焊接时开启烟雾净化器。","离开工位前将烙铁放回支架并关闭电源。"]', 'MAINTENANCE', '温度显示跳变，已确认维修，预计 12 月 12 日恢复。', 'B302 · 中部焊接区 2 号位', -1.2, 0.9, 0.75, 0),
    ('dev-b302-w01', 'lab-b302', 'B302-WS-01', 'EDA 工作站', '计算工作站', 'Atlas P3（演示配置）', 'WORKSTATION', '用于原理图、PCB 设计与嵌入式程序编译下载。', '[{"label":"处理器","value":"8 核 / 3.6 GHz"},{"label":"内存","value":"32 GB"},{"label":"软件","value":"EDA / 嵌入式 IDE（教学授权）"}]', '["工程文件请保存到网盘。","下载器使用后放回工具柜。"]', 'AVAILABLE', NULL, 'B302 · 东侧设计区', 3.2, 0.75, 0.7, 0);

INSERT INTO lab_layout_edition (laboratory_id, published_json) VALUES
    ('lab-a201', '{"layout":{"laboratoryId":"lab-a201","width":14,"depth":9,"windows":[-4,0,4],"doorZ":3,"items":[{"kind":"BENCH","x":-2.9,"z":-3.55,"w":4.6,"d":0.8,"id":"lab-a201-f0"},{"kind":"BENCH","x":4.6,"z":-3.55,"w":1.6,"d":0.8,"id":"lab-a201-f1"},{"kind":"DESK","x":-2.5,"z":0.2,"w":5.2,"d":0.8,"id":"lab-a201-f2"},{"kind":"CHAIR","x":-4.1,"z":0.95,"id":"lab-a201-f3"},{"kind":"CHAIR","x":-2.5,"z":0.95,"id":"lab-a201-f4"},{"kind":"CHAIR","x":-0.9,"z":0.95,"rotationY":0.35,"id":"lab-a201-f5"},{"kind":"DESK","x":-2.5,"z":2.5,"w":5.2,"d":0.8,"id":"lab-a201-f6"},{"kind":"CHAIR","x":-4.1,"z":3.2,"id":"lab-a201-f7"},{"kind":"CHAIR","x":-2.5,"z":3.25,"rotationY":-0.2,"id":"lab-a201-f8"},{"kind":"CHAIR","x":-0.9,"z":3.2,"id":"lab-a201-f9"},{"kind":"DESK","x":3.4,"z":0.5,"w":1.4,"d":0.9,"rotationY":-0.3,"id":"lab-a201-f10"},{"kind":"CHAIR","x":3.65,"z":1.35,"rotationY":-0.3,"id":"lab-a201-f11"},{"kind":"CABINET","x":-6.65,"z":-2.2,"rotationY":1.5707963267948966,"id":"lab-a201-f12"},{"kind":"CABINET","x":-6.65,"z":-1.2,"rotationY":1.5707963267948966,"id":"lab-a201-f13"},{"kind":"WHITEBOARD","x":-6.94,"z":0.9,"rotationY":1.5707963267948966,"id":"lab-a201-f14"},{"kind":"SINK","x":-6.6,"z":-3.7,"rotationY":1.5707963267948966,"id":"lab-a201-f15"},{"kind":"SHELF","x":6.5,"z":-1,"rotationY":-1.5707963267948966,"id":"lab-a201-f16"},{"kind":"PLANT","x":6.2,"z":-4,"id":"lab-a201-f17"},{"kind":"PLANT","x":6.2,"z":3.9,"id":"lab-a201-f18"},{"kind":"PLANT","x":-6.4,"z":2,"id":"lab-a201-f19"}]},"devices":[{"id":"dev-a201-p01","laboratoryId":"lab-a201","code":"A201-PR-01","name":"FDM 3D 打印机 1 号","category":"增材制造","model":"Forma FX-300（演示型号）","modelKind":"PRINTER","description":"熔融沉积成型打印机，适合结构件、外壳和装配验证样件的快速打样。","specifications":[{"label":"成型尺寸","value":"300 × 300 × 320 mm"},{"label":"层厚","value":"0.08–0.32 mm"},{"label":"支持材料","value":"PLA / PETG / TPU"},{"label":"喷嘴","value":"0.4 mm（可换 0.6 mm）"}],"instructions":["首次使用需完成实验室安全培训。","打印前确认平台已清洁并完成自动调平。","超过 4 小时的打印任务请分时段预约。","使用结束后取下模型并清理废料盒。"],"status":"AVAILABLE","position":{"x":-4.4,"y":0.9,"z":-3.45,"rotationY":0},"locationLabel":"A201 · 北侧成型台 1 号位"},{"id":"dev-a201-p02","laboratoryId":"lab-a201","code":"A201-PR-02","name":"FDM 3D 打印机 2 号","category":"增材制造","model":"Forma FX-300（演示型号）","modelKind":"PRINTER","description":"与 1 号机同型号，适合并行打印同一项目的不同零件。","specifications":[{"label":"成型尺寸","value":"300 × 300 × 320 mm"},{"label":"层厚","value":"0.08–0.32 mm"},{"label":"支持材料","value":"PLA / PETG"},{"label":"喷嘴","value":"0.4 mm"}],"instructions":["首次使用需完成实验室安全培训。","打印前确认平台已清洁并完成自动调平。","使用结束后取下模型并清理废料盒。"],"status":"AVAILABLE","position":{"x":-2.9,"y":0.9,"z":-3.45,"rotationY":0},"locationLabel":"A201 · 北侧成型台 2 号位"},{"id":"dev-a201-p03","laboratoryId":"lab-a201","code":"A201-PR-03","name":"光固化 3D 打印机","category":"增材制造","model":"Lumen R8（演示型号）","modelKind":"RESIN_PRINTER","description":"高精度光固化打印机，适合细节丰富的小尺寸零件与外观模型。","specifications":[{"label":"成型尺寸","value":"218 × 123 × 260 mm"},{"label":"XY 精度","value":"28 µm"},{"label":"材料","value":"标准光敏树脂"}],"instructions":["操作树脂时须佩戴丁腈手套与护目镜。","打印件需在清洗固化站完成后处理。"],"status":"MAINTENANCE","statusNote":"成型平台无法归零，已确认维修，等待备件。","position":{"x":-1.4,"y":0.9,"z":-3.45,"rotationY":0},"locationLabel":"A201 · 北侧成型台 3 号位"},{"id":"dev-a201-l01","laboratoryId":"lab-a201","code":"A201-LC-01","name":"激光切割机","category":"激光加工","model":"Beamline C6040（演示型号）","modelKind":"LASER_CUTTER","description":"CO₂ 激光切割雕刻机，用于亚克力、椴木板等板材的切割与雕刻。","specifications":[{"label":"工作幅面","value":"600 × 400 mm"},{"label":"激光功率","value":"60 W"},{"label":"可加工材料","value":"亚克力 / 椴木板 / 纸板"}],"instructions":["禁止加工 PVC 等含氯材料。","加工全程不得离开设备。","开机前确认排风系统已启动。"],"status":"AVAILABLE","position":{"x":2,"y":0,"z":-3.3,"rotationY":0},"locationLabel":"A201 · 北侧加工区"},{"id":"dev-a201-c01","laboratoryId":"lab-a201","code":"A201-CN-01","name":"桌面数控铣床","category":"数控加工","model":"Mill D3（演示型号）","modelKind":"CNC","description":"三轴桌面铣床，用于铝合金、工程塑料小零件的精加工。","specifications":[{"label":"行程","value":"300 × 180 × 90 mm"},{"label":"主轴转速","value":"最高 24000 rpm"},{"label":"材料","value":"6061 铝 / POM / 亚克力"}],"instructions":["须在管理员陪同下完成首次操作。","加工前确认工件夹紧并关闭防护罩。"],"status":"AVAILABLE","position":{"x":4.6,"y":0.9,"z":-3.45,"rotationY":0},"locationLabel":"A201 · 东北角加工台"},{"id":"dev-a201-w01","laboratoryId":"lab-a201","code":"A201-WS-01","name":"图形工作站 1 号","category":"计算工作站","model":"Atlas P5（演示配置）","modelKind":"WORKSTATION","description":"用于三维建模、切片与结构仿真的高性能工作站。","specifications":[{"label":"处理器","value":"16 核 / 3.8 GHz"},{"label":"显卡","value":"专业图形卡 16 GB"},{"label":"内存","value":"64 GB"},{"label":"软件","value":"CAD / 切片 / 有限元（教学授权）"}],"instructions":["个人文件请保存到网盘，本机每日清理。","禁止安装未授权软件。"],"status":"AVAILABLE","position":{"x":-4.1,"y":0.75,"z":0.2,"rotationY":0},"locationLabel":"A201 · 中部计算区 1 号座"},{"id":"dev-a201-w02","laboratoryId":"lab-a201","code":"A201-WS-02","name":"图形工作站 2 号","category":"计算工作站","model":"Atlas P5（演示配置）","modelKind":"WORKSTATION","description":"用于三维建模、切片与结构仿真的高性能工作站。","specifications":[{"label":"处理器","value":"16 核 / 3.8 GHz"},{"label":"显卡","value":"专业图形卡 16 GB"},{"label":"内存","value":"64 GB"}],"instructions":["个人文件请保存到网盘，本机每日清理。","禁止安装未授权软件。"],"status":"AVAILABLE","position":{"x":-2.5,"y":0.75,"z":0.2,"rotationY":0},"locationLabel":"A201 · 中部计算区 2 号座"},{"id":"dev-a201-w03","laboratoryId":"lab-a201","code":"A201-WS-03","name":"图形工作站 3 号","category":"计算工作站","model":"Atlas P3（演示配置）","modelKind":"WORKSTATION","description":"早期配置工作站。","specifications":[{"label":"处理器","value":"8 核 / 3.2 GHz"},{"label":"内存","value":"32 GB"}],"instructions":["设备停用期间不接受预约。"],"status":"DISABLED","statusNote":"主板故障，已停用，待报废评估。","position":{"x":-0.9,"y":0.75,"z":0.2,"rotationY":0},"locationLabel":"A201 · 中部计算区 3 号座"},{"id":"dev-a201-s01","laboratoryId":"lab-a201","code":"A201-SC-01","name":"三维扫描仪","category":"测量扫描","model":"Optis S2（演示型号）","modelKind":"SCANNER","description":"结构光三维扫描仪，配合转台用于逆向建模与尺寸检测。","specifications":[{"label":"精度","value":"0.05 mm"},{"label":"单幅范围","value":"200 × 150 mm"},{"label":"输出格式","value":"STL / OBJ / PLY"}],"instructions":["反光或透明物体需先喷涂显像剂。","扫描完成后将标定板放回收纳盒。"],"status":"AVAILABLE","position":{"x":3.4,"y":0.75,"z":0.5,"rotationY":-0.3},"locationLabel":"A201 · 东侧扫描台"}],"stored":[]}'),
    ('lab-b302', '{"layout":{"laboratoryId":"lab-b302","width":12,"depth":8,"windows":[-3,1,4.4],"doorZ":2.6,"items":[{"kind":"BENCH","x":-1.6,"z":-3.05,"w":6.6,"d":0.8,"id":"lab-b302-f0"},{"kind":"CHAIR","x":-4.1,"z":-2.3,"id":"lab-b302-f1"},{"kind":"CHAIR","x":-2.4,"z":-2.3,"rotationY":0.2,"id":"lab-b302-f2"},{"kind":"CHAIR","x":-0.2,"z":-2.3,"id":"lab-b302-f3"},{"kind":"CHAIR","x":1.1,"z":-2.25,"rotationY":-0.25,"id":"lab-b302-f4"},{"kind":"BENCH","x":-2.3,"z":0.65,"w":4.4,"d":0.9,"id":"lab-b302-f5"},{"kind":"CHAIR","x":-3.4,"z":1.5,"id":"lab-b302-f6"},{"kind":"CHAIR","x":-1.2,"z":1.5,"id":"lab-b302-f7"},{"kind":"DESK","x":3.2,"z":0.6,"w":1.6,"d":0.8,"id":"lab-b302-f8"},{"kind":"CHAIR","x":3.2,"z":1.35,"id":"lab-b302-f9"},{"kind":"CABINET","x":-5.65,"z":-1.6,"rotationY":1.5707963267948966,"id":"lab-b302-f10"},{"kind":"CABINET","x":-5.65,"z":-0.6,"rotationY":1.5707963267948966,"id":"lab-b302-f11"},{"kind":"WHITEBOARD","x":-5.94,"z":1.2,"rotationY":1.5707963267948966,"id":"lab-b302-f12"},{"kind":"SHELF","x":5.5,"z":-1.6,"rotationY":-1.5707963267948966,"id":"lab-b302-f13"},{"kind":"PLANT","x":5.3,"z":-3.5,"id":"lab-b302-f14"},{"kind":"PLANT","x":5.2,"z":3.4,"id":"lab-b302-f15"},{"kind":"PLANT","x":-5.4,"z":-3.5,"id":"lab-b302-f16"}]},"devices":[{"id":"dev-b302-o01","laboratoryId":"lab-b302","code":"B302-OS-01","name":"数字示波器 1 号","category":"测量仪器","model":"Wavelab 2204（演示型号）","modelKind":"OSCILLOSCOPE","description":"四通道数字存储示波器，适合电机驱动、电源纹波与通信时序的调试。","specifications":[{"label":"带宽","value":"200 MHz"},{"label":"通道","value":"4 模拟通道"},{"label":"采样率","value":"2 GSa/s"},{"label":"存储深度","value":"50 Mpts"}],"instructions":["测量高压电路须使用差分探头。","使用后将探头收回探头架。"],"status":"AVAILABLE","position":{"x":-4.1,"y":0.9,"z":-2.95,"rotationY":0},"locationLabel":"B302 · 北侧测量台 1 号位"},{"id":"dev-b302-g01","laboratoryId":"lab-b302","code":"B302-SG-01","name":"函数信号发生器","category":"测量仪器","model":"Signa F80（演示型号）","modelKind":"SIGNAL_GENERATOR","description":"双通道任意波形发生器，提供正弦、方波、脉冲及调制信号。","specifications":[{"label":"频率范围","value":"1 µHz – 80 MHz"},{"label":"通道","value":"2"},{"label":"输出幅度","value":"1 mVpp – 10 Vpp"}],"instructions":["输出端禁止短路。","使用后将输出关闭再断电。"],"status":"AVAILABLE","position":{"x":-2.9,"y":0.9,"z":-2.95,"rotationY":0},"locationLabel":"B302 · 北侧测量台 2 号位"},{"id":"dev-b302-u01","laboratoryId":"lab-b302","code":"B302-PS-01","name":"可编程直流电源","category":"电源设备","model":"Volta 3303（演示型号）","modelKind":"POWER_SUPPLY","description":"三路输出线性直流电源，适合为开发板和模拟电路供电。","specifications":[{"label":"输出","value":"2 × 30 V / 3 A + 5 V / 3 A"},{"label":"纹波","value":"≤ 1 mVrms"}],"instructions":["上电前确认限流值。","更换接线前先关闭输出。"],"status":"AVAILABLE","position":{"x":-1.8,"y":0.9,"z":-2.95,"rotationY":0},"locationLabel":"B302 · 北侧测量台 3 号位"},{"id":"dev-b302-o02","laboratoryId":"lab-b302","code":"B302-OS-02","name":"数字示波器 2 号","category":"测量仪器","model":"Wavelab 1104（演示型号）","modelKind":"OSCILLOSCOPE","description":"四通道数字示波器，适合课程实验与常规信号观测。","specifications":[{"label":"带宽","value":"100 MHz"},{"label":"通道","value":"4 模拟通道"},{"label":"采样率","value":"1 GSa/s"}],"instructions":["测量高压电路须使用差分探头。","使用后将探头收回探头架。"],"status":"AVAILABLE","position":{"x":-0.2,"y":0.9,"z":-2.95,"rotationY":0},"locationLabel":"B302 · 北侧测量台 4 号位"},{"id":"dev-b302-a01","laboratoryId":"lab-b302","code":"B302-LA-01","name":"逻辑分析仪","category":"测量仪器","model":"Probe L32（演示型号）","modelKind":"LOGIC_ANALYZER","description":"32 通道逻辑分析仪，支持 I²C、SPI、UART、CAN 等协议解码。","specifications":[{"label":"通道","value":"32"},{"label":"采样率","value":"500 MSa/s"},{"label":"协议解码","value":"I²C / SPI / UART / CAN"}],"instructions":["连接被测板前确认共地。","输入电压不得超过 ±25 V。"],"status":"AVAILABLE","position":{"x":1.1,"y":0.9,"z":-2.95,"rotationY":0},"locationLabel":"B302 · 北侧测量台 5 号位"},{"id":"dev-b302-s01","laboratoryId":"lab-b302","code":"B302-SD-01","name":"焊接工作台 1 号","category":"焊接工位","model":"Solder S90 工位（演示配置）","modelKind":"SOLDERING","description":"恒温焊台配烟雾净化器与放大镜灯，适合贴片与插件焊接。","specifications":[{"label":"温度范围","value":"200–480 ℃"},{"label":"功率","value":"90 W"},{"label":"配套","value":"烟雾净化器 / 放大镜灯 / 防静电垫"}],"instructions":["焊接时开启烟雾净化器。","离开工位前将烙铁放回支架并关闭电源。","佩戴防静电手环。"],"status":"AVAILABLE","position":{"x":-3.4,"y":0.9,"z":0.75,"rotationY":0},"locationLabel":"B302 · 中部焊接区 1 号位"},{"id":"dev-b302-s02","laboratoryId":"lab-b302","code":"B302-SD-02","name":"焊接工作台 2 号","category":"焊接工位","model":"Solder S90 工位（演示配置）","modelKind":"SOLDERING","description":"恒温焊台配烟雾净化器与放大镜灯。","specifications":[{"label":"温度范围","value":"200–480 ℃"},{"label":"功率","value":"90 W"}],"instructions":["焊接时开启烟雾净化器。","离开工位前将烙铁放回支架并关闭电源。"],"status":"MAINTENANCE","statusNote":"温度显示跳变，已确认维修，预计 12 月 12 日恢复。","position":{"x":-1.2,"y":0.9,"z":0.75,"rotationY":0},"locationLabel":"B302 · 中部焊接区 2 号位"},{"id":"dev-b302-w01","laboratoryId":"lab-b302","code":"B302-WS-01","name":"EDA 工作站","category":"计算工作站","model":"Atlas P3（演示配置）","modelKind":"WORKSTATION","description":"用于原理图、PCB 设计与嵌入式程序编译下载。","specifications":[{"label":"处理器","value":"8 核 / 3.6 GHz"},{"label":"内存","value":"32 GB"},{"label":"软件","value":"EDA / 嵌入式 IDE（教学授权）"}],"instructions":["工程文件请保存到网盘。","下载器使用后放回工具柜。"],"status":"AVAILABLE","position":{"x":3.2,"y":0.75,"z":0.7,"rotationY":0},"locationLabel":"B302 · 东侧设计区"}],"stored":[]}');

INSERT INTO lab_schedule_block (laboratory_id, booking_date, slot_id, reason) VALUES
    ('lab-a201', DATE_ADD(@today, INTERVAL 2 DAY), 'slot-1', '课程教学占用'),
    ('lab-b302', DATE_ADD(@today, INTERVAL 1 DAY), 'slot-3', '课程教学占用'),
    ('lab-b302', DATE_ADD(@today, INTERVAL 1 DAY), 'slot-4', '课程教学占用'),
    ('lab-a201', DATE_ADD(@today, INTERVAL 3 DAY), 'slot-5', '周日晚间闭馆'),
    ('lab-b302', DATE_ADD(@today, INTERVAL 3 DAY), 'slot-5', '周日晚间闭馆');

INSERT INTO reservation (id, applicant_id, device_id, booking_date, slot_id, purpose, status, created_at, review_note, reviewer_id, checked_in_at) VALUES
    ('r-1001', 'stu-demo-01', 'dev-a201-p01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-2', '课程设计：减速器外壳打样', 'IN_USE', TIMESTAMP(DATE_ADD(@today, INTERVAL -3 DAY), '21:14:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '10:00:00')),
    ('r-1002', 'stu-demo-01', 'dev-a201-w01', DATE_ADD(@today, INTERVAL 1 DAY), 'slot-3', '机械设计课程：轴系有限元分析', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '13:02:00'), '已批准，请提前 10 分钟到场签到。', 'adm-demo-01', NULL),
    ('r-1003', 'stu-demo-01', 'dev-b302-o01', DATE_ADD(@today, INTERVAL 2 DAY), 'slot-1', '创新项目：电机驱动板 PWM 波形测试', 'PENDING', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '22:40:00'), NULL, NULL, NULL),
    ('r-1004', 'stu-demo-01', 'dev-a201-l01', DATE_ADD(@today, INTERVAL 4 DAY), 'slot-4', '结构设计竞赛：亚克力底板切割', 'PENDING', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '08:55:00'), NULL, NULL, NULL),
    ('r-0991', 'stu-demo-01', 'dev-a201-s01', DATE_ADD(@today, INTERVAL -2 DAY), 'slot-3', '逆向建模：叶轮三维扫描', 'COMPLETED', TIMESTAMP(DATE_ADD(@today, INTERVAL -5 DAY), '10:21:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '14:00:00')),
    ('r-0985', 'stu-demo-01', 'dev-a201-p02', DATE_ADD(@today, INTERVAL -5 DAY), 'slot-1', '夹具样件打印', 'COMPLETED', TIMESTAMP(DATE_ADD(@today, INTERVAL -7 DAY), '19:30:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL -5 DAY), '08:00:00')),
    ('r-0979', 'stu-demo-01', 'dev-b302-s01', DATE_ADD(@today, INTERVAL -6 DAY), 'slot-4', '传感器模块焊接', 'CANCELLED', TIMESTAMP(DATE_ADD(@today, INTERVAL -8 DAY), '16:48:00'), NULL, NULL, NULL),
    ('r-0970', 'stu-demo-01', 'dev-a201-c01', DATE_ADD(@today, INTERVAL -7 DAY), 'slot-2', '铝合金连接件加工', 'REJECTED', TIMESTAMP(DATE_ADD(@today, INTERVAL -9 DAY), '09:12:00'), '该时段已安排课程教学，请改选其他时段。', 'adm-demo-01', NULL),
    ('r-0962', 'stu-demo-01', 'dev-a201-w02', DATE_ADD(@today, INTERVAL -9 DAY), 'slot-5', '毕业设计建模', 'EXPIRED', TIMESTAMP(DATE_ADD(@today, INTERVAL -11 DAY), '20:05:00'), '超过签到时间未到场，系统标记为已过期。', NULL, NULL),
    ('r-1010', 'stu-demo-02', 'dev-a201-p02', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-2', '机器人底盘支架打印', 'IN_USE', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '11:20:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '10:00:00')),
    ('r-1011', 'stu-demo-03', 'dev-a201-w02', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-3', '流体仿真课程作业', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '15:45:00'), NULL, 'adm-demo-01', NULL),
    ('r-1012', 'stu-demo-04', 'dev-a201-l01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-3', '建筑模型椴木板切割', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -3 DAY), '18:03:00'), NULL, 'adm-demo-01', NULL),
    ('r-1013', 'stu-demo-05', 'dev-b302-o01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-2', '开关电源纹波测量', 'IN_USE', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '09:30:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '10:00:00')),
    ('r-1014', 'stu-demo-06', 'dev-b302-s01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-4', '智能车主控板焊接', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '10:12:00'), NULL, 'adm-demo-01', NULL),
    ('r-1015', 'stu-demo-07', 'dev-a201-p01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-3', '无人机机臂打印', 'PENDING', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '07:58:00'), NULL, NULL, NULL),
    ('r-1016', 'stu-demo-08', 'dev-a201-s01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-4', '文物复制品扫描建模', 'PENDING', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '09:05:00'), NULL, NULL, NULL),
    ('r-1017', 'stu-demo-09', 'dev-b302-g01', DATE_ADD(@today, INTERVAL 1 DAY), 'slot-1', '滤波器频响测试', 'PENDING', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '20:16:00'), NULL, NULL, NULL),
    ('r-1018', 'stu-demo-10', 'dev-b302-w01', DATE_ADD(@today, INTERVAL 1 DAY), 'slot-2', 'PCB 布线与 DRC 检查', 'PENDING', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '08:31:00'), NULL, NULL, NULL),
    ('r-1019', 'stu-demo-05', 'dev-a201-c01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-1', '电机座铣削', 'COMPLETED', TIMESTAMP(DATE_ADD(@today, INTERVAL -4 DAY), '14:22:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '08:00:00')),
    ('r-1020', 'stu-demo-03', 'dev-a201-w01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-1', '网格划分与求解', 'COMPLETED', TIMESTAMP(DATE_ADD(@today, INTERVAL -3 DAY), '22:10:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '08:00:00')),
    ('r-1021', 'stu-demo-02', 'dev-b302-a01', DATE_ADD(@today, INTERVAL 2 DAY), 'slot-3', 'CAN 总线通信调试', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '12:40:00'), NULL, 'adm-demo-01', NULL),
    ('r-1022', 'stu-demo-04', 'dev-a201-p02', DATE_ADD(@today, INTERVAL 1 DAY), 'slot-4', '模型连接件打印', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '17:26:00'), NULL, 'adm-demo-01', NULL),
    ('r-1023', 'stu-demo-07', 'dev-b302-o02', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-5', '飞控 IMU 信号观测', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '21:50:00'), NULL, 'adm-demo-01', NULL),
    ('r-1024', 'stu-demo-08', 'dev-a201-w02', DATE_ADD(@today, INTERVAL 3 DAY), 'slot-2', '渲染输出', 'REJECTED', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '08:15:00'), '用途与设备开放范围不符，请改用公共机房。', 'adm-demo-01', NULL),
    ('r-1025', 'stu-demo-04', 'dev-b302-u01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-1', '运放电路供电测试', 'COMPLETED', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '19:00:00'), NULL, 'adm-demo-01', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '08:00:00')),
    ('r-1026', 'stu-demo-10', 'dev-a201-c01', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-3', '轴承座精加工', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '16:34:00'), NULL, 'adm-demo-01', NULL),
    ('r-1027', 'stu-demo-09', 'dev-b302-o02', DATE_ADD(@today, INTERVAL 0 DAY), 'slot-3', '运放带宽测量', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '11:08:00'), NULL, 'adm-demo-01', NULL),
    ('r-1009', 'stu-demo-09', 'dev-b302-s02', DATE_ADD(@today, INTERVAL 2 DAY), 'slot-2', '电源模块返修焊接', 'APPROVED', TIMESTAMP(DATE_ADD(@today, INTERVAL -4 DAY), '15:12:00'), '设备已转入维修，此预约受影响，待管理员联系调整。', 'adm-demo-01', NULL);

INSERT INTO repair_ticket (id, device_id, reporter_id, title, description, severity, status, attachments_json, affected_reservation_ids, created_at, updated_at) VALUES
    ('rp-303', 'dev-a201-w01', 'stu-demo-01', '开机偶发蓝屏', '运行仿真软件约 20 分钟后蓝屏重启，事件日志提示显卡驱动错误，已复现 2 次。', 'MEDIUM', 'OPEN', '[]', '[]', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '09:12:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '09:12:00')),
    ('rp-304', 'dev-b302-o02', 'stu-demo-05', 'CH2 探头补偿异常', 'CH2 接校准信号后方波边沿明显过冲，更换探头后仍存在。', 'LOW', 'OPEN', '[]', '[]', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '16:40:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '16:40:00')),
    ('rp-301', 'dev-a201-p03', 'stu-demo-07', '成型平台无法归零', '打印到第 3 层时模型脱落，平台归零时有异响，无法完成自检。', 'HIGH', 'IN_PROGRESS', '[]', '[]', TIMESTAMP(DATE_ADD(@today, INTERVAL -3 DAY), '09:40:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '14:10:00')),
    ('rp-302', 'dev-b302-s02', 'stu-demo-06', '温度显示跳变', '设定 350 ℃ 时显示在 310–390 ℃ 之间跳动，烙铁头温度不稳定。', 'MEDIUM', 'IN_PROGRESS', '[]', '["r-1009"]', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '15:20:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '10:00:00')),
    ('rp-298', 'dev-a201-l01', 'stu-demo-04', '排风风机噪音大', '启动排风后有明显金属摩擦声。', 'LOW', 'RESOLVED', '[]', '[]', TIMESTAMP(DATE_ADD(@today, INTERVAL -8 DAY), '10:30:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL -5 DAY), '15:00:00')),
    ('rp-290', 'dev-a201-w03', 'stu-demo-03', '无法开机', '按下电源键无反应，指示灯不亮。', 'HIGH', 'CLOSED', '[]', '[]', TIMESTAMP(DATE_ADD(@today, INTERVAL -16 DAY), '13:15:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL -12 DAY), '09:30:00')),
    ('rp-285', 'dev-a201-s01', 'stu-demo-01', '转台转动卡顿', '自动扫描时转台在约 180° 位置停顿。', 'LOW', 'CLOSED', '[]', '[]', TIMESTAMP(DATE_ADD(@today, INTERVAL -22 DAY), '16:05:00'), TIMESTAMP(DATE_ADD(@today, INTERVAL -20 DAY), '11:00:00'));

INSERT INTO repair_timeline (ticket_id, event_at, label, note) VALUES
    ('rp-303', TIMESTAMP(DATE_ADD(@today, INTERVAL 0 DAY), '09:12:00'), '提交报修', '等待管理员确认故障'),
    ('rp-304', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '16:40:00'), '提交报修', '等待管理员确认故障'),
    ('rp-301', TIMESTAMP(DATE_ADD(@today, INTERVAL -3 DAY), '09:40:00'), '提交报修', NULL),
    ('rp-301', TIMESTAMP(DATE_ADD(@today, INTERVAL -3 DAY), '11:05:00'), '管理员确认故障', '设备转为维护中，暂停新预约'),
    ('rp-301', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '14:10:00'), '等待备件', 'Z 轴限位开关已下单'),
    ('rp-302', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '15:20:00'), '提交报修', NULL),
    ('rp-302', TIMESTAMP(DATE_ADD(@today, INTERVAL -2 DAY), '16:02:00'), '管理员确认故障', '设备转为维护中；1 条已批准预约受影响'),
    ('rp-302', TIMESTAMP(DATE_ADD(@today, INTERVAL -1 DAY), '10:00:00'), '维修中', '更换发热芯，预计 12 月 12 日恢复'),
    ('rp-298', TIMESTAMP(DATE_ADD(@today, INTERVAL -8 DAY), '10:30:00'), '提交报修', NULL),
    ('rp-298', TIMESTAMP(DATE_ADD(@today, INTERVAL -8 DAY), '14:00:00'), '管理员确认故障', NULL),
    ('rp-298', TIMESTAMP(DATE_ADD(@today, INTERVAL -5 DAY), '15:00:00'), '维修完成', '更换风机轴承，设备恢复可用'),
    ('rp-290', TIMESTAMP(DATE_ADD(@today, INTERVAL -16 DAY), '13:15:00'), '提交报修', NULL),
    ('rp-290', TIMESTAMP(DATE_ADD(@today, INTERVAL -16 DAY), '15:40:00'), '管理员确认故障', NULL),
    ('rp-290', TIMESTAMP(DATE_ADD(@today, INTERVAL -12 DAY), '09:30:00'), '关闭工单', '主板损坏，设备停用并进入报废评估'),
    ('rp-285', TIMESTAMP(DATE_ADD(@today, INTERVAL -22 DAY), '16:05:00'), '提交报修', NULL),
    ('rp-285', TIMESTAMP(DATE_ADD(@today, INTERVAL -21 DAY), '09:20:00'), '管理员确认故障', NULL),
    ('rp-285', TIMESTAMP(DATE_ADD(@today, INTERVAL -20 DAY), '10:40:00'), '维修完成', '清理转台齿轮并重新标定'),
    ('rp-285', TIMESTAMP(DATE_ADD(@today, INTERVAL -20 DAY), '11:00:00'), '关闭工单', NULL);

COMMIT;
