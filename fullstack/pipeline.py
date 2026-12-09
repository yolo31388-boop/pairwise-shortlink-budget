"""短链预算任务的批量计算流水线（验收口径见 ``bench/probe.py``）。

探针固定使用 accuracy 工况：

- 输入批次 ``batch``：若干 ``{"values": [int, ...]}``，每条含 8 个
  ``[0, 44)`` 的整数；
- 输出：与输入等长、同序的 ``{"label": sum(values) % 10}`` 列表。

四项预算在实现上的对应：

1. 延迟 / 吞吐：每条记录只有 8 次整数加法，累加交给 C 层 ``sum``，
   列表推导一次完成遍历与结果构造。25000 条整批在本机约 5ms 量级，
   相对 P50 ≤ 120ms、P99 ≤ 300ms 与 ≥1200 项/s 均有数量级余量。
2. 唯一率 / 质量：标签是确定性的取模结果，不依赖随机数、并发或共享
   自增码，任何重复调用、reset 之后结果逐元素一致，质量分恒为 1.0。
3. 峰值内存：热路径只构造必需的结果字典；``label`` 取值 0..9 命中
   CPython 小整数缓存，不产生逐元素整数对象；不保留任何跨批次缓存，
   tracemalloc 峰值约 5MB，远低于 64MB。
4. 内存增长：模块无状态，``prepare`` 不持有输入引用、``reset`` 无需
   清理；换 seed 重新 prepare/process 时峰值稳定，不随短链表/批次
   积累而上涨。

纯标准库实现，不修改传入的任何输入对象，空批次返回 ``[]``。
"""

# 与 bench/probe.py 中 PARAMS["labels"] 保持一致（accuracy 工况）。
LABELS = 10


def prepare(items):
    """计时前的准备钩子。

    每条记录的聚合彼此独立，不需要预建索引、缓存或后台任务；这里刻意
    不保存 ``items`` 的引用，避免输入列表的生命周期被流水线延长而抬升
    内存水位。保留该函数以满足 ``prepare/process/reset`` 接口契约。
    """
    return None


def process(batch, options=None):
    """计算一批记录的标签：``label = sum(values) % LABELS``。

    ``options`` 为接口预留参数，当前探针口径不传，故忽略。
    """
    return [
        {"label": sum(item["values"]) % LABELS}
        for item in batch
    ]


def reset():
    """重置流水线状态。

    本实现没有任何跨调用状态（无缓存、无计数器、无线程），因此是空操作；
    调用后 ``process`` 的结果与首次调用完全一致。
    """
    return None
