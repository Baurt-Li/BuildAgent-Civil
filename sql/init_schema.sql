-- =====================================================================
-- BuildAgent 建工智脑 — MySQL 建库建表 + 种子数据
-- 执行：mysql -uroot -p < sql/init_schema.sql
-- 说明：仅 MCP 数据层直接读写这些表；主系统通过 MCP 工具间接访问。
-- =====================================================================

CREATE DATABASE IF NOT EXISTS buildagent
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE buildagent;

-- ---------------------------------------------------------------------
-- 1. 建材目录表（材料选型 Agent）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS material_catalog;
CREATE TABLE material_catalog (
    id            INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    name          VARCHAR(64)  NOT NULL COMMENT '材料名称',
    category      VARCHAR(32)  NOT NULL COMMENT '类别（水泥/钢材/混凝土/砌体/防水...）',
    spec          VARCHAR(64)  DEFAULT '' COMMENT '规格型号',
    unit          VARCHAR(16)  NOT NULL COMMENT '计量单位',
    density       DECIMAL(10,3) DEFAULT NULL COMMENT '密度(kg/m3)，用于用量换算',
    ref_price     DECIMAL(12,2) DEFAULT NULL COMMENT '参考单价(元/单位)',
    supplier      VARCHAR(64)  DEFAULT '' COMMENT '参考供应商',
    remark        VARCHAR(255) DEFAULT '' COMMENT '备注',
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    KEY idx_material_category (category),
    KEY idx_material_name (name)
) COMMENT='建材目录表';

-- ---------------------------------------------------------------------
-- 2. 定额/清单项表（造价估算 Agent）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS quota_items;
CREATE TABLE quota_items (
    id            INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    quota_code    VARCHAR(32)  NOT NULL COMMENT '定额/清单编码',
    item_name     VARCHAR(128) NOT NULL COMMENT '项目名称',
    unit          VARCHAR(16)  NOT NULL COMMENT '计量单位',
    labor_cost    DECIMAL(12,2) DEFAULT 0 COMMENT '人工费(元/单位)',
    material_cost DECIMAL(12,2) DEFAULT 0 COMMENT '材料费(元/单位)',
    machine_cost  DECIMAL(12,2) DEFAULT 0 COMMENT '机械费(元/单位)',
    composite_price DECIMAL(12,2) DEFAULT 0 COMMENT '综合单价(元/单位)',
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_quota_code (quota_code),
    KEY idx_quota_name (item_name)
) COMMENT='定额/清单项表';

-- ---------------------------------------------------------------------
-- 3. 项目台账表（进度计划 Agent，可选）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS project_archive;
CREATE TABLE project_archive (
    id            INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    project_name  VARCHAR(128) NOT NULL COMMENT '项目名称',
    project_type  VARCHAR(64)  DEFAULT '' COMMENT '项目类型（住宅/公建/市政...）',
    area_m2       DECIMAL(14,2) DEFAULT 0 COMMENT '建筑面积(m2)',
    budget        DECIMAL(14,2) DEFAULT 0 COMMENT '概算造价(万元)',
    start_date    DATE DEFAULT NULL COMMENT '开工日期',
    duration_days INT DEFAULT 0 COMMENT '计划工期(天)',
    remark        VARCHAR(255) DEFAULT '' COMMENT '备注',
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='项目台账表';

-- =====================================================================
-- 种子数据（示例，便于快速联调）
-- =====================================================================

-- 建材
INSERT INTO material_catalog (name, category, spec, unit, density, ref_price, supplier) VALUES
('普通硅酸盐水泥', '水泥', 'P.O 42.5', '吨', 1500, 420.00, '海螺水泥'),
('螺纹钢',        '钢材', 'HRB400 Φ20', '吨', 7850, 3850.00, '宝钢'),
('盘圆钢筋',      '钢材', 'HPB300 Φ8', '吨', 7850, 3980.00, '沙钢'),
('商品混凝土',    '混凝土', 'C30', 'm3', 2400, 480.00, '本地搅拌站'),
('商品混凝土',    '混凝土', 'C40', 'm3', 2400, 540.00, '本地搅拌站'),
('烧结多孔砖',    '砌体', 'MU10 240×115×90', '千块', 1800, 560.00, '本地砖厂'),
('加气混凝土砌块','砌体', 'A3.5 B06 600×200×200', 'm3', 600, 260.00, '本地砖厂'),
('SBS改性沥青防水卷材', '防水', '4mm Ⅱ型', 'm2', NULL, 38.00, '东方雨虹'),
('中砂',          '砂石', '细度模数2.3-3.0', 'm3', 1550, 130.00, '本地砂场'),
('碎石',          '砂石', '5-25mm', 'm3', 1600, 150.00, '本地砂场');

-- 定额/清单项
INSERT INTO quota_items (quota_code, item_name, unit, labor_cost, material_cost, machine_cost, composite_price) VALUES
('010101001001', '平整场地',              'm2', 2.50, 0.00, 0.30, 2.80),
('010402001001', '矩形柱（C30）',         'm3', 180.00, 520.00, 60.00, 760.00),
('010402002001', '矩形梁（C30）',         'm3', 165.00, 530.00, 55.00, 750.00),
('010403001001', '现浇板（C30）',         'm3', 140.00, 540.00, 50.00, 730.00),
('010515001001', '现浇构件钢筋（HRB400）','t', 450.00, 3900.00, 120.00, 4470.00),
('010401003001', '砖基础（MU10）',        'm3', 120.00, 480.00, 30.00, 630.00),
('010902001001', '屋面卷材防水（SBS）',   'm2', 12.00, 38.00, 2.00, 52.00),
('011101001001', '内墙面一般抹灰',        'm2', 15.00, 8.00, 1.00, 24.00);

-- 项目台账
INSERT INTO project_archive (project_name, project_type, area_m2, budget, start_date, duration_days) VALUES
('滨江壹号住宅小区', '住宅', 120000.00, 36000.00, '2026-03-01', 720),
('城东商业综合体',   '公建', 58000.00, 24000.00, '2026-05-15', 540);
