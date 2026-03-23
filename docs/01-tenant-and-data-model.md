# 多租户隔离与数据模型设计（Tenant-first）

## 角色与租户
- **Tenant（公司/租户）**：每家公司一套 HR 业务域数据与知识库 KB。
- **HR 用户**：可以属于多个 tenant（你选择：`opt-multi-hr`）。
- **数据隔离规则**：所有 HR 端点都只能访问当前 tenant 范围内的数据。

## 隔离视角结构图
```mermaid
flowchart TD
  subgraph Platform[平台]
    AdminCreateTenant[平台管理员创建 Tenant]
    AdminAssign[平台管理员加入 HR 到 Tenant]
  end

  subgraph TenantScope[tenant_id 作用域]
    KB[knowledge_bases（tenant 归属）]
    JD[hr_job_descriptions（tenant 归属）]
    Rubric[hr_rubrics（tenant 归属）]
    Candidate[hr_candidates（tenant 归属）]
    Resume[hr_resumes（tenant 归属，可选 raw_text 控制）]
    Eval[hr_evaluations（tenant 归属，evaluation_json 落库）]
    StatusHistory[hr_candidate_status_history（tenant 归属）]
  end

  HRUser[HR 用户] -->|鉴权后得到 tenant_id| TenantScope
```

## 建议新增/调整的表字段（概念层）
> 你当前 `knowledge_bases` 没有 tenant 字段；本次设计要求“KB 隔离必须落地”，所以至少需要：
- `knowledge_bases.tenant_id`
- `knowledge_documents` / `document_chunks` / 向量元数据里也要携带 tenant_id 或能通过 document_id/metadata 追溯到 tenant_id。

### HR 域表（所有表至少 tenant_id）
1. `hr_job_descriptions`
   - `tenant_id`
   - `job_title / department / job_level`
   - `input_payload_json`
   - `dj_json`、`dj_text?`
   - `version`、`created_at`

2. `hr_rubrics`
   - `tenant_id`
   - `job_description_id?`
   - `name`
   - `rubric_json`（强制 JSON，可由 LLM 输出/校验）
   - `pass_threshold`、`interview_threshold`

3. `hr_candidates`
   - `tenant_id`
   - `name / email? / phone? / source?`
   - `created_at`

4. `hr_resumes`
   - `tenant_id`
   - `candidate_id`
   - `filename`
   - `raw_text`（默认建议截断/压缩策略参数化）
   - `parsed_at`、`parse_error?`

5. `hr_evaluations`
   - `tenant_id`
   - `candidate_id`
   - `job_description_id?` 或 `job_requirements_snapshot_json`
   - `rubric_id`
   - `standards_kb_ids`（建议 JSON 数组）
   - `evaluation_json`（强制结构化输出）
   - `overall_score`

6. `hr_candidate_status_history`
   - `tenant_id`
   - `candidate_id`
   - `from_status / to_status`
   - `note?`
   - `created_at`

## 访问校验规则（端点级清单）
每个 HR API 在处理输入对象时执行：
- 校验 `knowledge_base_id` 是否属于当前 tenant
- 校验 `rubric_id/job_description_id` 是否属于当前 tenant
- 校验 `candidate_id` 是否属于当前 tenant
- 写入任何 HR 域表必须带 `tenant_id`

### 错误码策略（设计层）
- tenant 对象不属于当前 tenant：
  - 返回 `403 Forbidden`（推荐：避免信息泄露）
  - 或返回 `404 Not Found`（隐藏存在性，合规偏好）

