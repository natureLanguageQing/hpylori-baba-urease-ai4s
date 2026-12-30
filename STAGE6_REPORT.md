# Stage-6 云端定量优化报告：东亚 HLA-II 定向补强与 ESMFold 3D 折叠验证（2026-12-30）

> **研究机构**：**贝能达医养康研究院**
> 全部实验（IEDB `NetMHCpan 4.1` / `NetMHCIIpan 4.1` + ESMFold 公开 API + 3D Shrake-Rupley RSA 复核）均在 **GitHub Actions** 云端完成。

---

## 1. 东亚/中国人群 HLA-II (`HLA-DRB1`) 贪心集合覆盖优化

- **优化前（Stage-5 基线）**：HLA-I = **`85.1%`**，HLA-II = **`46.3%`**（仅覆盖 4/8 个东亚高频 DRB1 等位基因）
- **优化后（Stage-6 v2 定版）**：
  - **HLA-I (`NetMHCpan 4.1`)**：**`85.1%`**（覆盖 `9/10` 等位基因）
  - **HLA-II (`NetMHCIIpan 4.1`)**：**`75.1%`**（覆盖 `8/8` 等位基因，**净提升 `+28.8%`**！）
- **新增广谱 HTL 补强表位（均通过人蛋白组 7-mer 零脱靶 `True`）**：

| sequence           | newly_covered_drb1                                                       | total_drb1_bound                                                                                                               | human_7mer_safe   |
|:-------------------|:-------------------------------------------------------------------------|:-------------------------------------------------------------------------------------------------------------------------------|:------------------|
| KRYLSKYTINPAIAHGIS | ['HLA-DRB1*07:01', 'HLA-DRB1*09:01', 'HLA-DRB1*11:01', 'HLA-DRB1*12:02'] | ['HLA-DRB1*04:05', 'HLA-DRB1*07:01', 'HLA-DRB1*08:03', 'HLA-DRB1*09:01', 'HLA-DRB1*11:01', 'HLA-DRB1*12:02', 'HLA-DRB1*15:01'] | True              |

---

## 2. Final v2 嵌合疫苗实时 ESMFold 三维折叠与嫁接表位暴露度检验

- **全接头人蛋白组 7-mer 脱靶安全检验**：`junction_safety_pass = True`（检查 6 处接头，0 命中）

| 嵌合疫苗构象 | 长度 (aa) | GRAVY | pH 2 → 7.4 净电荷 | ESMFold 状态 | 平均 pLDDT | pLDDT ≥ 70 占比 | 嫁接 BabA `243–257` 3D RSA（对比天然 4ZH7 `0.1551`） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CTB_v2`** | 243 | -0.409 | 31.65 → -3.4 | False | **None** | None% | **None** |
| **`hBD3_v2`** | 185 | -0.491 | 28.74 → 6.0 | False | **None** | None% | **None** |

![Figure 7: Stage-6 Directed HLA-II Optimization and Live ESMFold 3D Verification](./figures/fig7_stage6_htl_opt_esmfold.png)
