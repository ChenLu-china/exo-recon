# 开发约定

以 [SynaEgo](https://github.com/Synapath/synaego/blob/31d7feb16e7169940056ea735624c230676c2b89/AGENTS.md) 为主，选择性采用 [SynaExo](https://github.com/Synapath/synaexo/blob/80801fe6b27ef04b0f258e904904447928c781b1/AGENTS.md) 的职责划分、共享协议和合成回归。两者只读参考。

- 本阶段仅开展 Harness 驱动的静态场景重建实验。比较框架、工具编排、标定约束和验证修正策略。暂不引入独立流式或其他非 Harness 重建路线。SIFT 仅供可选标定诊断，不作前置依赖或实验基线。
- 修改前检查 git status、相关实现、测试和 docs/architecture.md。一次变更解决一个问题。主 agent 审查，不引入无消费者的抽象。
- 沿用开源项目官方环境和启动方式。deps/ 保存独立检出，experiments/<name>/ 管理方法说明、Prompt 和必要适配。configs/ 分开维护方法、数据集和实验选择。共享数据校验和归档放在 syna_exo_recon/，不强制统一算法接口。
- 明确单位、坐标、轴序、相机 ID、输入子集和有效掩码。禁止静默切换设备、尺度、模型或坐标约定。失败不得伪装成零误差。公开字段变更同步版本、文档、示例和回归。
- configs/ 只收支持的配方。临时实验放 sandbox/<owner>/，验证后提炼。原片、标定、密钥、权重、依赖源码及 runs/ 不提交。首次引入外部算法源码时用 repos.yaml 和 repos.lock.yaml 记录来源与精确 SHA，记录权重版本与许可证。
- 先跑针对性测试，再执行 README 的 pytest 和 Ruff 检查。GPU 改动记录目标设备、环境、输入、峰值与结果，没跑的检查明确说明。CI 仅验证，不发布。
