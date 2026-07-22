# ERP Lite

一个仿 ERPNext/Frappe 思路的最小可运行 ERP 骨架：**元数据驱动**（DocType 注册表 + 通用 CRUD 引擎）+ RBAC 权限 + Draft/Submit/Cancel 工作流，覆盖库存、财务、销售/采购/CRM、以及服装生产（裁剪/缝纫/质检/打包）五大模块。

## 架构

```
app/
  core/                       框架层，所有模块共用
    database.py                SQLAlchemy engine/session（默认 SQLite，改 DATABASE_URL 环境变量即可切 PostgreSQL）
    base_model.py               BaseDocMixin: 每个"单据"共有字段 (name/owner/docstatus/creation/modified)
    meta.py                     DOCTYPE_REGISTRY: 模拟 Frappe 的 DocType 元数据表，登记每个业务对象的权限矩阵
    security.py                 密码哈希 + JWT 签发/校验
    permissions.py              require_permission(doctype, action) —— 依据角色 + DOCTYPE_REGISTRY 做权限判断
    crud.py                     generic_crud_router(model, doctype, ...) —— 一套引擎生成所有 DocType 的增删改查
    workflow.py                 submit_doc/cancel_doc —— Draft(0) -> Submitted(1) -> Cancelled(2) 状态机
    seed.py                     启动时建表 + 播种角色和管理员账号
  modules/
    users/          用户、角色、登录鉴权 (JWT)
    inventory/       Item / Warehouse / Stock Entry / Bin（库存余额）—— 出入库过账更新库存
    finance/          Account(科目树) / Journal Entry / GL Entry —— 记账凭证过账生成总账分录，试算平衡表
    sales_crm/        Customer / Supplier / Lead / Quotation / Sales Order / Purchase Order —— 报价单可转销售订单
    manufacturing/    Work Order(生产工单) / Cutting Order(裁剪单) / Sewing Output(缝纫产量) /
                       Quality Inspection(质检单) / Packing List(打包单) —— 工单进度看板聚合各环节数量
  static/                       三个不依赖任何前端框架/CDN 的图形化页面，同源调用上面的 API
    common.css / common.js        共用的样式和登录态 (sessionStorage 存 token，三个页面共享登录)
    dashboard.html                 生产看板：全部工单完成度 + 单个工单流程进度 + 缝纫日产量趋势
    entry.html                     员工录入：选工单后点几下填数字提交裁剪/缝纫/质检/打包，不用碰 API 文档
    admin.html                     管理员：CSV 批量导入基础数据/生产日志 + 给员工开限权账号
```

### 为什么这么设计（对照 ERPNext/Frappe 的关键概念）

| ERPNext/Frappe 概念 | 本项目对应实现 |
|---|---|
| DocType 元数据 | `core/meta.py` 的 `DOCTYPE_REGISTRY`，用装饰器 `@register_doctype(...)` 登记 |
| 通用 REST API `/api/resource/<DocType>` | `core/crud.py` 的 `generic_crud_router`，一套代码服务所有模型 |
| Role Permission Manager | `core/permissions.py`，权限矩阵存在 `DOCTYPE_REGISTRY` 里，Administrator 超级权限直通 |
| 可提交单据 (docstatus 0/1/2) | `core/base_model.py` 的 `docstatus` 字段 + `core/workflow.py` |
| Server Script / on_submit hook | `submit_doc(db, doc, on_submit=...)` 的回调参数，例如库存过账、总账过账都是这样接入的 |
| Data Import Tool | `generic_crud_router` 自动带的 `POST {prefix}/bulk`，逐行用 SAVEPOINT 插入，单行失败不影响其它行 |
| 列表页筛选 | `generic_crud_router` 的 `GET {prefix}/` 支持任意匹配字段名的 query 参数做等值过滤，如 `?work_order_id=3` |

这套框架的关键点：**新增一个模块只需要三步** —— 定义 SQLAlchemy 模型、用 `@register_doctype` 登记权限、用 `generic_crud_router` 生成 CRUD 路由，无需重复写增删改查代码。有特殊业务逻辑（如过账、转换单据）的地方才单独写自定义 endpoint。

## 运行

```powershell
cd erp-lite
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

首次启动会自动建表并播种：
- 管理员账号：`admin` / `admin123`
- 角色：Administrator / Stock User / Accounts User / Sales User / Purchase User / Manufacturing User

三个图形化页面（不用碰 API 文档就能日常使用）：

| 页面 | 地址 | 给谁用 |
|---|---|---|
| 生产看板 | http://127.0.0.1:8000/dashboard | 看进度、看趋势 |
| 员工录入 | http://127.0.0.1:8000/entry | 车间员工每天录裁剪/缝纫/质检/打包数字 |
| 管理员导入 | http://127.0.0.1:8000/admin | 批量导入物料/客户等基础数据、批量导入历史生产记录、给员工开账号 |
| Swagger API 文档 | http://127.0.0.1:8000/docs | 需要调所有接口、或本文档里没覆盖的操作时用 |

三个页面共用登录状态（存在浏览器 `sessionStorage` 里）——在任意一个页面登录一次，切到另外两个页面不用重新登录，关掉标签页才会清掉。

**给员工开账号**：在"管理员导入"页面的"员工账号管理"里，填用户名/姓名/密码，勾选角色（比如只勾 `Manufacturing User`），员工就能用这个账号登录"员工录入"页面，只能看到和操作生产模块，看不到财务、改不了权限。

**批量导入**：在"管理员导入"页选数据类型（物料/仓库/客户/供应商/缝纫产量记录），点"填入示例表头"看格式，粘贴 CSV 或直接选文件上传，"预览"确认一下再"开始上传"；每一行独立提交，某几行数据有问题不会影响其它行导入成功，失败的行会列出具体报错。

## 典型调用流程 (curl)

### 1. 登录拿 token

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -d "username=admin&password=admin123"
```

把返回的 `access_token` 放到后续请求的 `Authorization: Bearer <token>` 头里。

### 2. 库存：建物料/仓库 -> 入库 -> 查库存

```bash
curl -X POST .../api/inventory/items/ -d '{"item_code":"FAB-001","item_name":"棉布","uom":"Meter"}'
curl -X POST .../api/inventory/warehouses/ -d '{"warehouse_name":"原料仓"}'
curl -X POST .../api/inventory/stock-entries \
  -d '{"purpose":"Receipt","posting_date":"2026-07-22","items":[{"item_id":1,"warehouse_id":1,"qty":500,"rate":12}]}'
curl -X POST .../api/inventory/stock-entries/1/submit
curl .../api/inventory/stock-balance
```

### 3. 财务：建科目 -> 记账凭证 -> 过账 -> 试算平衡表

```bash
curl -X POST .../api/finance/accounts/ -d '{"account_name":"银行存款","account_type":"Asset"}'
curl -X POST .../api/finance/accounts/ -d '{"account_name":"实收资本","account_type":"Equity"}'
curl -X POST .../api/finance/journal-entries \
  -d '{"posting_date":"2026-07-22","accounts":[{"account_id":1,"debit":100000,"credit":0},{"account_id":2,"debit":0,"credit":100000}]}'
curl -X POST .../api/finance/journal-entries/1/submit
curl .../api/finance/trial-balance
```

### 4. 销售：报价单 -> 提交 -> 转销售订单

```bash
curl -X POST .../api/sales-crm/customers/ -d '{"customer_name":"ABC Trading"}'
curl -X POST .../api/sales-crm/quotations \
  -d '{"customer_id":1,"posting_date":"2026-07-22","items":[{"item_code":"FAB-001","qty":100,"rate":15}]}'
curl -X POST .../api/sales-crm/quotations/1/submit
curl -X POST .../api/sales-crm/quotations/1/convert-to-sales-order
```

### 5. 生产（服装厂场景）：工单 -> 裁剪 -> 缝纫产量 -> 质检 -> 打包 -> 进度看板

```bash
curl -X POST .../api/manufacturing/work-orders/ -d '{"item_code":"SHIRT-M","qty_to_produce":1000}'
curl -X POST .../api/manufacturing/cutting-orders/ \
  -d '{"work_order_id":1,"fabric_item_code":"FAB-001","qty_layers":50,"qty_pieces_planned":1000,"qty_pieces_actual":980}'
curl -X POST .../api/manufacturing/sewing-output \
  -d '{"work_order_id":1,"sewing_line":"L1","operator":"张三","produced_qty":300,"defect_qty":5}'
curl -X POST .../api/manufacturing/quality-inspections/ \
  -d '{"work_order_id":1,"inspection_type":"Final","sample_size":50,"qty_accepted":48,"qty_rejected":2,"result":"Accepted"}'
curl -X POST .../api/manufacturing/packing-lists/ \
  -d '{"work_order_id":1,"carton_no":"CTN-001","qty_packed":300,"gross_weight":45.5}'
curl .../api/manufacturing/work-orders/1/progress
```

（以上 POST 请求实际调用需加 `-H "Content-Type: application/json" -H "Authorization: Bearer <token>"`，为方便阅读省略。）

## 这个骨架够不够用？下一步怎么扩展

- **加新单据类型**：照抄 `modules/inventory` 的模式——建模型、`@register_doctype` 登记权限、`generic_crud_router` 挂路由，特殊流程再单独写 endpoint。
- **多子表单据**（有明细行的单据）参考 `sales_crm/api.py` 的 `_create_doc_with_items`，不能用通用 CRUD（子表不是主表字段）。
- **前端**：这里只做了后端 API，可以配 React/Vue + Ant Design Pro 这类中后台模板对接 REST 接口；ERPNext 本身前端是 Frappe 自带的 Desk UI，短期没必要重造。
- **报表/打印/审批流/多币种/多仓库成本核算**这些 ERPNext 的深水区功能，此骨架都没做，需要的话可以在对应模块里逐步加。
- **如果目标是真正生产可用、功能对标 ERPNext**：更现实的路径是直接部署开源 ERPNext/Frappe（Docker 一键起），在其基础上用 Frappe 的 Custom DocType/Custom Script 做服装厂特化（裁剪车间、缝纫车间产能追踪等），而不是从零重写一遍——工作量会小一个数量级。这个骨架的价值是帮你理解 ERPNext 的核心设计思路，或者用于需要完全自主可控/轻量化的场景。
