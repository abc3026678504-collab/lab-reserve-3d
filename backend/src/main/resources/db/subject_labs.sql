-- Run against the selected project database after schema.sql, or against an existing installation.
-- Only rooms absent at the start are installed. Retrying preserves edited layouts and equipment.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE subject_rooms (
    id VARCHAR(64) PRIMARY KEY, name VARCHAR(100), building VARCHAR(100), room VARCHAR(40),
    description TEXT, layout JSON
);
CREATE TEMPORARY TABLE subject_devices LIKE device;

INSERT INTO subject_rooms VALUES
    ('lab-c203', '生物显微实验室', '生命科学楼', 'C203', '观察植物教学切片、昆虫模型与叶片表面，记录显微图像。', '{"laboratoryId":"lab-c203","width":10,"depth":8,"windows":[-3,1,3.5],"doorZ":2.5,"items":[{"id":"lab-c203-f0","kind":"BENCH","x":-2.3,"z":-2.5,"w":2,"d":1.05},{"id":"lab-c203-f1","kind":"CHAIR","x":-2.3,"z":-1.52},{"id":"lab-c203-f2","kind":"BENCH","x":2.4,"z":-2.5,"w":2,"d":1.05},{"id":"lab-c203-f3","kind":"CHAIR","x":2.4,"z":-1.52},{"id":"lab-c203-f4","kind":"BENCH","x":-1.5,"z":1.2,"w":2,"d":1.05},{"id":"lab-c203-f5","kind":"CHAIR","x":-1.5,"z":2.1799999999999997},{"id":"lab-c203-f6","kind":"SHELF","x":4.3,"z":1.8,"rotationY":-1.5708},{"id":"lab-c203-f7","kind":"WHITEBOARD","x":-4.92,"z":-1.4,"w":2.2,"rotationY":1.5708},{"id":"lab-c203-f8","kind":"PLANT","x":4.35,"z":-3.3}]}'),
    ('lab-d204', '基础化学实验室', '理科实验楼', 'D204', '用于物质称量、溶液酸碱度测量与基础搅拌教学。', '{"laboratoryId":"lab-d204","width":11,"depth":8,"windows":[-3,1,3.5],"doorZ":2.5,"items":[{"id":"lab-d204-f0","kind":"BENCH","x":-3.2,"z":-2.5,"w":2,"d":1.05},{"id":"lab-d204-f1","kind":"CHAIR","x":-3.2,"z":-1.52},{"id":"lab-d204-f2","kind":"BENCH","x":0,"z":-2.5,"w":2,"d":1.05},{"id":"lab-d204-f3","kind":"CHAIR","x":0,"z":-1.52},{"id":"lab-d204-f4","kind":"BENCH","x":2.6,"z":0.8,"w":2,"d":1.05},{"id":"lab-d204-f5","kind":"CHAIR","x":2.6,"z":1.78},{"id":"lab-d204-f6","kind":"SINK","x":4.8,"z":1.8,"rotationY":-1.5708},{"id":"lab-d204-f7","kind":"WHITEBOARD","x":-5.42,"z":-1.4,"w":2.2,"rotationY":1.5708},{"id":"lab-d204-f8","kind":"PLANT","x":4.85,"z":-3.3}]}'),
    ('lab-e105', '食品检测实验室', '食品科学楼', 'E105', '面向食品检测课程，测量糖度、色泽和样品质量。', '{"laboratoryId":"lab-e105","width":11,"depth":8,"windows":[-3,1,3.5],"doorZ":2.5,"items":[{"id":"lab-e105-f0","kind":"BENCH","x":-2.7,"z":-2.4,"w":2,"d":1.05},{"id":"lab-e105-f1","kind":"CHAIR","x":-2.7,"z":-1.42},{"id":"lab-e105-f2","kind":"BENCH","x":2.3,"z":-2.4,"w":2,"d":1.05},{"id":"lab-e105-f3","kind":"CHAIR","x":2.3,"z":-1.42},{"id":"lab-e105-f4","kind":"BENCH","x":0,"z":1.2,"w":2,"d":1.05},{"id":"lab-e105-f5","kind":"CHAIR","x":0,"z":2.1799999999999997},{"id":"lab-e105-f6","kind":"SINK","x":4.8,"z":1.8,"rotationY":-1.5708},{"id":"lab-e105-f7","kind":"WHITEBOARD","x":-5.42,"z":-1.4,"w":2.2,"rotationY":1.5708},{"id":"lab-e105-f8","kind":"PLANT","x":4.85,"z":-3.3}]}'),
    ('lab-f301', '物理光学实验室', '基础物理楼', 'F301', '用于透镜成像、照度测量与光学图像记录。', '{"laboratoryId":"lab-f301","width":12,"depth":8,"windows":[-3,1,3.5],"doorZ":2.5,"items":[{"id":"lab-f301-f0","kind":"BENCH","x":-2.8,"z":0.8,"w":2.6,"d":1.05},{"id":"lab-f301-f1","kind":"CHAIR","x":-2.8,"z":1.78},{"id":"lab-f301-f2","kind":"BENCH","x":2.8,"z":-2.4,"w":2,"d":1.05},{"id":"lab-f301-f3","kind":"CHAIR","x":2.8,"z":-1.42},{"id":"lab-f301-f4","kind":"BENCH","x":-2.8,"z":-2.4,"w":2,"d":1.05},{"id":"lab-f301-f5","kind":"CHAIR","x":-2.8,"z":-1.42},{"id":"lab-f301-f6","kind":"CABINET","x":5.3,"z":1.8,"rotationY":-1.5708},{"id":"lab-f301-f7","kind":"WHITEBOARD","x":-5.92,"z":-1.4,"w":2.2,"rotationY":1.5708},{"id":"lab-f301-f8","kind":"PLANT","x":5.35,"z":-3.3}]}');

INSERT INTO subject_devices (id, laboratory_id, code, name, category, model, model_kind, description, specifications_json, instructions_json, status, location_label, pos_x, pos_y, pos_z, rotation_y) VALUES
    ('dev-c203-mi-01', 'lab-c203', 'C203-MI-01', '双目生物显微镜', '显微观察', 'MI-01 教学型', 'MICROSCOPE', '观察洋葱表皮等植物教学切片，辨认细胞轮廓。', '[{"label":"放大倍率","value":"40–400 倍"}]', '["观察结束后收好教学切片，罩上防尘罩。"]', 'AVAILABLE', 'C203 · 一号实验台', -2.3, 0.9, -2.5, 0),
    ('dev-c203-st-01', 'lab-c203', 'C203-ST-01', '体视显微镜', '显微观察', 'ST-01 教学型', 'STEREOSCOPE', '低倍观察叶脉、种子和昆虫模型的表面结构。', '[{"label":"放大倍率","value":"10–40 倍"}]', '["用调焦旋钮找到清晰图像，镜片请用镜头纸清洁。"]', 'AVAILABLE', 'C203 · 二号实验台', 2.4, 0.9, -2.5, 0),
    ('dev-c203-im-01', 'lab-c203', 'C203-IM-01', '显微图像工作站', '图像记录', 'IM-01 教学型', 'WORKSTATION', '查看显微照片，标注比例尺并整理观察记录。', '[{"label":"配套软件","value":"图像测量与标注"}]', '["结束前请导出个人图像。"]', 'AVAILABLE', 'C203 · 三号实验台', -1.5, 0.9, 1.2, 0),
    ('dev-d204-ab-01', 'lab-d204', 'D204-AB-01', '分析天平', '精密称量', 'AB-01 教学型', 'BALANCE', '称量教学样品，比较不同称量方法的读数。', '[{"label":"读数精度","value":"0.1 mg"}]', '["称量前确认水平，读数时关闭防风罩。"]', 'AVAILABLE', 'D204 · 一号实验台', -3.2, 0.9, -2.5, 0),
    ('dev-d204-ph-01', 'lab-d204', 'D204-PH-01', '台式酸度计', '酸碱度测量', 'PH-01 教学型', 'PH_METER', '测量教学用水溶液的酸碱度。', '[{"label":"显示单位","value":"pH"}]', '["按仪器旁的说明检查电极，结束后归位。"]', 'AVAILABLE', 'D204 · 二号实验台', 0, 0.9, -2.5, 0),
    ('dev-d204-ms-01', 'lab-d204', 'D204-MS-01', '磁力搅拌器', '搅拌设备', 'MS-01 教学型', 'STIRRER', '用于基础化学课程中的液体混匀演示。', '[{"label":"功能","value":"无加热磁力搅拌"}]', '["确认容器放稳后再开始搅拌。"]', 'AVAILABLE', 'D204 · 三号实验台', 2.6, 0.9, 0.8, 0),
    ('dev-e105-br-01', 'lab-e105', 'E105-BR-01', '数字糖度计', '糖度检测', 'BR-01 教学型', 'REFRACTOMETER', '测量果汁等食品样品的可溶性固形物含量。', '[{"label":"读数单位","value":"°Bx（糖度）"}]', '["使用后用软布清洁测量槽。"]', 'AVAILABLE', 'E105 · 一号实验台', -2.7, 0.9, -2.4, 0),
    ('dev-e105-cl-01', 'lab-e105', 'E105-CL-01', '食品色差仪', '色泽检测', 'CL-01 教学型', 'COLORIMETER', '比较果皮、饼干等样品的颜色差异。', '[{"label":"颜色空间","value":"CIE L*a*b*"}]', '["测量前检查校准板，结束后盖好测量口。"]', 'AVAILABLE', 'E105 · 二号实验台', 2.3, 0.9, -2.4, 0),
    ('dev-e105-eb-01', 'lab-e105', 'E105-EB-01', '样品电子天平', '样品称量', 'EB-01 教学型', 'BALANCE', '称量食品样品和空容器，记录质量差异。', '[{"label":"读数精度","value":"0.01 g"}]', '["使用称量容器，保持秤盘清洁。"]', 'AVAILABLE', 'E105 · 三号实验台', 0, 0.9, 1.2, 0),
    ('dev-f301-ob-01', 'lab-f301', 'F301-OB-01', '透镜成像光具座', '几何光学', 'OB-01 教学型', 'OPTICAL_BENCH', '沿带刻度的滑轨移动透镜和光屏，观察成像位置。', '[{"label":"滑轨长度","value":"1 m"}]', '["移动透镜时握住镜架，避免触摸镜面。"]', 'AVAILABLE', 'F301 · 一号实验台', -2.8, 0.9, 0.8, 0),
    ('dev-f301-lx-01', 'lab-f301', 'F301-LX-01', '数字照度计', '光照测量', 'LX-01 教学型', 'LUX_METER', '比较不同位置的照度，记录环境光的变化。', '[{"label":"显示单位","value":"勒克斯（lx）"}]', '["测量时避免遮挡探头，使用后盖好保护盖。"]', 'AVAILABLE', 'F301 · 二号实验台', 2.8, 0.9, -2.4, 0),
    ('dev-f301-im-01', 'lab-f301', 'F301-IM-01', '光学图像工作站', '图像记录', 'IM-01 教学型', 'WORKSTATION', '记录光屏图像，比较物距和成像大小。', '[{"label":"配套软件","value":"图像采集与测量"}]', '["导出记录后请退出个人账号。"]', 'AVAILABLE', 'F301 · 三号实验台', -2.8, 0.9, -2.4, 0);

START TRANSACTION;
DELETE seed FROM subject_rooms seed JOIN laboratory installed ON installed.id = seed.id;

INSERT INTO laboratory (id, name, building, room, description, open_hours, manager_name)
SELECT id, name, building, room, description, '周一至周日 08:00–21:00（12:00–14:00 午间关闭）', '周老师'
FROM subject_rooms;

INSERT INTO device (id, laboratory_id, code, name, category, model, model_kind, description, specifications_json, instructions_json, status, location_label, pos_x, pos_y, pos_z, rotation_y)
SELECT d.id, d.laboratory_id, d.code, d.name, d.category, d.model, d.model_kind, d.description, d.specifications_json, d.instructions_json, d.status, d.location_label, d.pos_x, d.pos_y, d.pos_z, d.rotation_y
FROM subject_devices d JOIN subject_rooms lab ON lab.id = d.laboratory_id;

INSERT INTO lab_layout_edition (laboratory_id, published_json)
SELECT lab.id, JSON_OBJECT('layout', lab.layout, 'stored', JSON_ARRAY(), 'devices', (
    SELECT JSON_ARRAYAGG(JSON_OBJECT(
        'id', d.id, 'laboratoryId', d.laboratory_id, 'code', d.code, 'name', d.name,
        'category', d.category, 'model', d.model, 'modelKind', d.model_kind, 'description', d.description,
        'specifications', d.specifications_json, 'instructions', d.instructions_json, 'status', d.status,
        'locationLabel', d.location_label,
        'position', JSON_OBJECT('x', d.pos_x, 'y', d.pos_y, 'z', d.pos_z, 'rotationY', d.rotation_y)
    )) FROM device d WHERE d.laboratory_id = lab.id
)) FROM subject_rooms lab;
COMMIT;

DROP TEMPORARY TABLE subject_devices, subject_rooms;
