# imgx-process — 图片结构处理工具

图片结构分析与编辑。区域检测、区域填充、复合图分割。

属于 ImageStack 三层架构的**结构处理层**。可调用 `imgx` 执行像素操作，不反向依赖。

## 定位

**输入：** 一张图片
**输出：** 结构化分析结果（JSON）和/或处理后的图片
**操作类型：** 启发式（非 100% 确定性）
**技术栈：** Python + Pillow（PIL）

### 和 imgx 的边界

| 操作 | 归属 | 理由 |
|------|------|------|
| 按坐标裁剪 | `imgx crop-rect` | 像素变换，确定性 |
| 按比例白边填充 | `imgx fit-aspect-ratio` | 像素变换，确定性 |
| 缩放/编码/去元数据 | `imgx` | 已有 |
| 查找连续区域 | `imgx-process find-regions` | 语义理解，启发式 |
| 填充指定区域 | `imgx-process fill-regions` | 需要理解区域含义 |
| 分割复合图 | `imgx-process split` | 组合操作 |

## CLI

```
imgx-process <ability> [inputs...] [options]
```

### find-regions — 查找连续区域

检测图片中的连续内容区域（非背景色像素的连通域）。

```
imgx-process find-regions input.png [options]
```

**参数：**

| 参数 | 默认 | 说明 |
|------|------|------|
| `--threshold` | 240 | 背景色亮度阈值 (0-255)。像素亮度 > 阈值视为背景。 |
| `--min-area` | 5000 | 最小区域面积（像素）。过滤噪点和微小区域。 |
| `--bg-color` | white | 背景色。支持 `white`、`black` 或 `R,G,B`（如 `255,255,255`）。 |
| `--stride` | 5 | 扫描步长。越小越精确但越慢。 |
| `--json` | — | JSON 格式化输出（默认是人类可读格式）。 |

**输出：**

```json
[
  {"x": 10, "y": 10, "width": 500, "height": 400},
  {"x": 520, "y": 10, "width": 300, "height": 400}
]
```

区域按左上到右下排序。`--json` 模式下只输出 JSON 数组到 stdout。

**算法：** 连通域分析（BFS flood-fill）。细节见 `docs/find-regions-algorithm.md`。

### fill-regions — 填充指定区域

用周围颜色填充图片的指定区域。

```
imgx-process fill-regions input.png --regions regions.json -o output.png [options]
```

**参数：**

| 参数 | 默认 | 说明 |
|------|------|------|
| `--regions` | 必需 | 区域定义 JSON 文件。支持 `-` 从 stdin 读取。 |
| `-o` | 必需 | 输出文件路径。 |
| `--pad` | 3 | 填充区域额外扩展像素数。 |
| `--method` | sample | 填充方式。见下文。 |

**填充方式：**

| 方式 | 行为 | 适用场景 |
|------|------|---------|
| `sample` | 采样区域周围像素，取中位色填充 | 白底上的文字遮挡 |
| `white` | 纯白 (255,255,255) 填充 | 需要明确白色块 |
| `blur` | 高斯模糊覆盖区域 | 需要柔化而非彻底遮盖 |

**输入 regions.json 格式（同 find-regions 输出）：**

```json
[
  {"x": 10, "y": 10, "width": 100, "height": 30},
  {"x": 50, "y": 50, "width": 200, "height": 40}
]
```

### split — 分割复合图

检测区域后，对每个区域调用 `imgx crop-rect` 裁剪输出。

```
imgx-process split input.png -o ./output/ [options]
```

**参数：**

| 参数 | 默认 | 说明 |
|------|------|------|
| `--threshold` | 240 | 传给 find-regions |
| `--min-area` | 5000 | 传给 find-regions |
| `-o` | ./output | 输出目录 |
| `--imgx-path` | imgx | imgx CLI 路径或命令 |
| `--suffix` | — | 输出文件名后缀 |
| `--format` | png | 输出格式（png/jpg），传给 imgx |
| `--dry-run` | — | 只输出区域 JSON，不执行裁剪 |
| `--json` | — | JSON 输出（用于程序消费） |

**内部流程：**

```
1. find-regions(input) → regions[]
2. 对每个 region:
     imgx run input --use crop-rect,x={x},y={y},width={w},height={h} --use to-{format} -o output/{basename}_R{i+1}.{format}
3. 输出处理报告
```

**输出（正常模式）：**

```
region_1.png  (10, 10) 500x400
region_2.png  (520, 10) 300x400
2 regions → ./output/
```

**输出（`--json` 模式）：**

```json
{
  "input": "input.png",
  "regions": [
    {"file": "region_1.png", "x": 10, "y": 10, "width": 500, "height": 400},
    {"file": "region_2.png", "x": 520, "y": 10, "width": 300, "height": 400}
  ],
  "stats": {
    "total_regions": 2,
    "output_dir": "./output/"
  }
}
```

## 依赖

### 运行时

- Python 3.10+
- Pillow（PIL）

### 可选

- `imgx` CLI（`split` 命令需要，`find-regions` 和 `fill-regions` 不需要）

## 测试策略

### find-regions

- 合成测试图（已知白色间隙的网格布局）
- 验证：区域数量正确，边界坐标在允许误差内（±5px）
- 边界测试：单图（1 区域）、全白图（0 区域）、无间隙拼图（1 区域）
- 阈值测试：不同阈值下的区域数稳定性

### fill-regions

- 合成测试图（带文字色块的白底图）
- 验证：填充后指定区域的像素值是否正确
- 边界测试：越界区域、重叠区域

### split

- 端到端测试：合成复合图 → 分割 → 验证每个输出文件存在且尺寸正确
- 依赖 imgx 可用性或 fake imgx 模式

## 错误处理

| 场景 | 行为 |
|------|------|
| 输入文件不存在 | 报错退出，exit code 1 |
| 区域 JSON 格式错误 | 报错并提示正确格式，exit code 2 |
| imgx 不在 PATH | 提示 `--imgx-path`，exit code 3 |
| find-regions 无结果 | 输出空数组/原图复制，exit code 0 |
| 输出目录无法写入 | 报错退出，exit code 4 |

## 待定（不包含在第一版）

- text detection（文字检测）：算法未收敛，等有稳定方案再加入
- upscale（放大）：属于 imgx-enhance 职责
- 背景色不是白色/黑色的场景：现版本只支持 white/black/RGB
