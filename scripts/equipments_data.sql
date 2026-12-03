
CREATE TABLE IF NOT EXISTS fancylab_seed_history (
    version VARCHAR(32) PRIMARY KEY
) ENGINE=InnoDB;

START TRANSACTION;
INSERT INTO fancylab_seed_history (version) VALUES ('demo-v1');

INSERT INTO labs (name, description, capacity, open_time, close_time, status, create_time, update_time) VALUES
('计算机实验室', '学生上机编程', 20, '08:00', '18:00', 1, NOW(), NOW());
SET @computing = LAST_INSERT_ID();

INSERT INTO labs (name, description, capacity, open_time, close_time, status, create_time, update_time) VALUES
('电子实验室', '电路与信号实验', 20, '08:00', '18:00', 1, NOW(), NOW());
SET @electronics = LAST_INSERT_ID();

INSERT INTO labs (name, description, img, location, capacity, open_time, close_time, status, create_time, update_time) VALUES
('物理实验室', '物理实验室', NULL, NULL, 20, '08:00', '18:00', 1, NOW(), NOW());
SET @physics = LAST_INSERT_ID();

INSERT INTO labs (name, description, img, location, capacity, open_time, close_time, status, create_time, update_time) VALUES
('化学实验室', '化学实验室', NULL, '综合实验楼301', 20, '08:00', '18:00', 1, NOW(), NOW());
SET @chemistry = LAST_INSERT_ID();

INSERT INTO labs (name, description, img, location, capacity, open_time, close_time, status, create_time, update_time) VALUES
('生物实验室', '生物实验室', NULL, '综合实验楼302', 20, '08:00', '18:00', 1, NOW(), NOW());
SET @biology = LAST_INSERT_ID();

INSERT INTO labs (name, description, img, location, capacity, open_time, close_time, status, create_time, update_time) VALUES
('人工智能实验室', '人工智能实验室', NULL, '综合实验楼401', 30, '08:00', '18:00', 1, NOW(), NOW());
SET @ai = LAST_INSERT_ID();

INSERT INTO labs (name, description, img, location, capacity, open_time, close_time, status, create_time, update_time) VALUES
('机器人实验室', '机器人实验室', NULL, '综合实验楼402', 20, '09:00', '17:00', 1, NOW(), NOW());
SET @robotics = LAST_INSERT_ID();

INSERT INTO labs (name, description, img, location, capacity, open_time, close_time, status, create_time, update_time) VALUES
('软件工程实验室', '软件工程实验室', NULL, '综合实验楼501', 40, '08:00', '20:00', 1, NOW(), NOW());
SET @software = LAST_INSERT_ID();

INSERT INTO equipments (lab_id, name, description, img, spec, quantity, status, create_time, update_time) VALUES
(@computing, 'RTX4090', '深度学习训练显卡', NULL, '24G 显存', 2, 1, NOW(), NOW()),
(@computing, '开发主机', '学生上机编程', NULL, 'i7 / 32G / 1T SSD', 20, 1, NOW(), NOW()),
(@computing, '投影仪', '讲课演示', NULL, '1080P', 1, 1, NOW(), NOW()),
(@computing, '千兆交换机', '机房组网', NULL, '24 口', 1, 1, NOW(), NOW()),

(@electronics, '示波器', '电路波形观测', NULL, '100MHz 双通道', 8, 1, NOW(), NOW()),
(@electronics, '信号发生器', '信号源实验', NULL, 'DDS 60MHz', 6, 1, NOW(), NOW()),
(@electronics, '数字万用表', '电子测量', NULL, '4 位半', 10, 0, NOW(), NOW()),
(@electronics, '直流稳压电源', '电路供电', NULL, '30V 5A', 8, 1, NOW(), NOW()),

(@physics, '光学实验台', '几何光学实验', NULL, '1.2m 隔振台', 4, 1, NOW(), NOW()),
(@physics, '氦氖激光器', '干涉衍射实验', NULL, '632.8nm', 2, 1, NOW(), NOW()),
(@physics, '力学轨道', '牛顿定律实验', NULL, '气垫导轨 1.5m', 3, 1, NOW(), NOW()),
(@physics, '分光计', '光谱测量', NULL, '0.1° 精度', 4, 1, NOW(), NOW()),

(@chemistry, '电子天平', '试剂称量', NULL, '0.1mg', 6, 1, NOW(), NOW()),
(@chemistry, '离心机', '样品分离', NULL, '4000rpm', 2, 1, NOW(), NOW()),
(@chemistry, '通风橱', '有机实验', NULL, '1.5m', 3, 1, NOW(), NOW()),
(@chemistry, 'pH 计', '溶液酸碱度', NULL, '0.01pH', 4, 1, NOW(), NOW()),

(@biology, '显微镜', '细胞观察', NULL, '1000x 光学', 10, 1, NOW(), NOW()),
(@biology, '恒温培养箱', '菌种培养', NULL, '室温 ~ 60℃', 2, 1, NOW(), NOW()),
(@biology, '移液器', '微量取样', NULL, '0.5-10μL', 20, 1, NOW(), NOW()),
(@biology, 'PCR 仪', '基因扩增', NULL, '96 孔', 1, 0, NOW(), NOW()),

(@ai, 'GPU 训练服务器', '大模型微调', NULL, '2 * RTX4090 / 128G', 1, 1, NOW(), NOW()),
(@ai, 'RTX4090', '深度学习训练显卡', NULL, '24G 显存', 4, 1, NOW(), NOW()),
(@ai, '深度相机', '视觉数据采集', NULL, 'RealSense D435i', 3, 1, NOW(), NOW()),
(@ai, '标注工作站', '数据集标注', NULL, 'i9 / 64G', 6, 1, NOW(), NOW()),

(@robotics, 'UR5 机械臂', '工业机械臂教学', NULL, '负载 5kg', 2, 1, NOW(), NOW()),
(@robotics, 'Livox 激光雷达', 'SLAM 建图', NULL, 'Mid-360', 3, 1, NOW(), NOW()),
(@robotics, 'RealSense 深度相机', '视觉抓取', NULL, 'D435i', 4, 1, NOW(), NOW()),
(@robotics, 'Jetson Orin', '边缘计算', NULL, '32G', 4, 1, NOW(), NOW()),

(@software, '开发主机', '项目实训', NULL, 'i7 / 32G / 1T SSD', 40, 1, NOW(), NOW()),
(@software, '显示器', '双屏开发', NULL, '27 寸 2K', 40, 1, NOW(), NOW()),
(@software, '投影仪', '答辩演示', NULL, '1080P', 2, 1, NOW(), NOW()),
(@software, '代码服务器', 'Git 与 CI', NULL, '8 核 / 32G', 1, 1, NOW(), NOW());

COMMIT;
