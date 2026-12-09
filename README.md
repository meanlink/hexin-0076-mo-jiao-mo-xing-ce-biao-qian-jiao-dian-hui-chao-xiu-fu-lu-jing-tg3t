# 末胶 · 模型册标签胶点回潮修覆路径

沪滨模型车社团在雨季整理陈列册的手工胶签。此前沿用固定晾放时间，状态仍潮时容易把签夹回原槽，发现异槽也难定位原签。末胶从已观察的潮、松、干转移学习处置建议，每一步保留实际观察并可根据新状态重排，最后由另一人核回原袋。样签、观察与时间全部模拟。

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:18505/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关 18505，API 19505，数据库 18005。接口见 `/openapi.json`。账号 admin、operator、viewer，密码为账号加 `-hexin-demo`。登录 `POST /auth/login` 获 JWT。

1. 08:10 查 `GET /labels/TAG-26`，原袋为 26。
2. 操作员向 `/labels/TAG-26/adhesive-cases` 录初态 `damp`，工作时标 120 分钟。
3. 用 `/adhesive-cases/{id}/route` 查预测路径第一步。动作等待窗未到也不能补录。
4. 到窗后若仍潮，通过 `/observe` 保存实际 `damp` 并申请重排。观察变松后，路径可选择静置加夹。
5. 观察从松转干，案卷达可归夹。管理员拒绝将标签放入第 27 袋。
6. 在 `/file` 录第 26 袋及 `ARCH-36`，保留实际步骤与归夹单。旁观者通过 `GET /adhesive-cases/{id}` 查依据。

用历史前态、动作、后态的频数加一平滑构造马尔可夫转移，有限两步动态规划最大化到干态的概率，平手按时间窗选。先后态、操作记录和原袋的约束独立于模型估计。五服务是 Nginx、FastAPI、worker、PostgreSQL、Redis。可启动 db 和 redis 后在 backend 安装依赖并运行 `uvicorn main:app` 与 `python -m core.queue_worker`。环境和枚举见 `.env.example`、SQL、`backend/domain`，许可证见 LICENSE。
