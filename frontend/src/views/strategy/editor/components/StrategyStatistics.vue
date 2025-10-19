<template>
  <div class="strategy-statistics">
    <div class="statistics-header">
      <h3 class="section-title">
        <el-icon class="title-icon">
          <DataAnalysis />
        </el-icon>
        业绩统计
      </h3>
      <div class="statistics-controls">
        <el-select
          v-model="selectedPeriod"
          size="small"
          style="width: 100px"
          @change="onPeriodChange"
        >
          <el-option label="全部" value="all" />
          <el-option label="近1年" value="1y" />
          <el-option label="近6月" value="6m" />
          <el-option label="近3月" value="3m" />
        </el-select>
        <el-button size="small" :icon="Download" @click="exportStatistics">
          导出
        </el-button>
      </div>
    </div>

    <!-- 使用标签页展示不同类型的统计 -->
    <el-tabs v-model="activeTab" type="border-card" size="small">
      <!-- 核心指标 -->
      <el-tab-pane label="核心指标" name="core">
        <el-table :data="coreMetricsData" size="small" border>
          <el-table-column prop="name" label="指标" width="100" />
          <el-table-column prop="value" label="策略值" align="center">
            <template #default="{ row }">
              <span :class="getValueClass(row.value, row.type)">
                {{ row.value }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="benchmark" label="基准值" align="center">
            <template #default="{ row }">
              <span :class="getValueClass(row.benchmark, row.type)">
                {{ row.benchmark }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="difference" label="差异" align="center">
            <template #default="{ row }">
              <span :class="getDifferenceClass(row.difference)">
                {{ row.difference }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 收益分析 -->
      <el-tab-pane label="收益分析" name="returns">
        <el-table :data="returnsData" size="small" border>
          <el-table-column prop="name" label="指标" width="120" />
          <el-table-column prop="value" label="数值" align="center">
            <template #default="{ row }">
              <span :class="getValueClass(row.value, row.type)">
                {{ row.value }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="说明" />
        </el-table>
      </el-tab-pane>

      <!-- 风险指标 -->
      <el-tab-pane label="风险指标" name="risk">
        <el-table :data="riskData" size="small" border>
          <el-table-column prop="name" label="指标" width="120" />
          <el-table-column prop="value" label="数值" align="center">
            <template #default="{ row }">
              <span :class="getValueClass(row.value, row.type)">
                {{ row.value }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="说明" />
        </el-table>
      </el-tab-pane>

      <!-- 交易统计 -->
      <el-tab-pane label="交易统计" name="trading">
        <el-table :data="tradingData" size="small" border>
          <el-table-column prop="name" label="指标" width="120" />
          <el-table-column prop="value" label="数值" align="center">
            <template #default="{ row }">
              <span :class="getValueClass(row.value, row.type)">
                {{ row.value }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="说明" />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from "vue";
import {
  DataAnalysis,
  Download,
  TrendCharts,
  Calendar,
  ArrowDown,
  Star
} from "@element-plus/icons-vue";

interface StatisticsData {
  totalReturn: number;
  annualReturn: number;
  annualVolatility: number;
  maxDrawdown: number;
  maxDrawdownDays: number;
  sharpeRatio: number;
  informationRatio: number;
  alpha: number;
  winRate: number;
  avgReturn: number;
  returnStd: number;
  skewness: number;
  var95: number;
  cvar95: number;
  downsideRisk: number;
  sortinoRatio: number;
  totalTrades: number;
  tradeWinRate: number;
  avgHoldingPeriod: number;
  turnover: number;
}

interface BenchmarkData {
  totalReturn: number;
  annualReturn: number;
  maxDrawdown: number;
  sharpeRatio: number;
}

const props = defineProps<{
  statistics: StatisticsData;
  benchmarkData?: BenchmarkData;
  loading?: boolean;
}>();

const emit = defineEmits<{
  periodChange: [period: string];
  export: [];
}>();

const selectedPeriod = ref("all");
const activeTab = ref("core");

// 核心指标数据
const coreMetricsData = computed(() => {
  return [
    {
      name: "总收益率",
      value: formatPercentage(props.statistics.totalReturn),
      benchmark: formatPercentage(props.benchmarkData?.totalReturn || 0),
      difference: formatPercentage(
        props.statistics.totalReturn - (props.benchmarkData?.totalReturn || 0)
      ),
      type: "return"
    },
    {
      name: "年化收益率",
      value: formatPercentage(props.statistics.annualReturn),
      benchmark: formatPercentage(props.benchmarkData?.annualReturn || 0),
      difference: formatPercentage(
        props.statistics.annualReturn - (props.benchmarkData?.annualReturn || 0)
      ),
      type: "return"
    },
    {
      name: "最大回撤",
      value: formatPercentage(props.statistics.maxDrawdown),
      benchmark: formatPercentage(props.benchmarkData?.maxDrawdown || 0),
      difference: formatPercentage(
        props.statistics.maxDrawdown - (props.benchmarkData?.maxDrawdown || 0)
      ),
      type: "drawdown"
    },
    {
      name: "夏普比率",
      value: formatNumber(props.statistics.sharpeRatio, 2),
      benchmark: formatNumber(props.benchmarkData?.sharpeRatio || 0, 2),
      difference: formatNumber(
        props.statistics.sharpeRatio - (props.benchmarkData?.sharpeRatio || 0),
        2
      ),
      type: "ratio"
    }
  ];
});

// 收益分析数据
const returnsData = computed(() => {
  return [
    {
      name: "胜率",
      value: formatPercentage(props.statistics.winRate),
      description: "盈利交易日占比",
      type: "percentage"
    },
    {
      name: "平均收益",
      value: formatPercentage(props.statistics.avgReturn),
      description: "日均收益率",
      type: "return"
    },
    {
      name: "收益标准差",
      value: formatPercentage(props.statistics.returnStd),
      description: "收益波动程度",
      type: "volatility"
    },
    {
      name: "偏度",
      value: formatNumber(props.statistics.skewness, 3),
      description: "收益分布偏斜度",
      type: "number"
    }
  ];
});

// 风险指标数据
const riskData = computed(() => {
  return [
    {
      name: "VaR (95%)",
      value: formatPercentage(props.statistics.var95),
      description: "95%置信度下的最大损失",
      type: "risk"
    },
    {
      name: "CVaR (95%)",
      value: formatPercentage(props.statistics.cvar95),
      description: "条件风险价值",
      type: "risk"
    },
    {
      name: "下行风险",
      value: formatPercentage(props.statistics.downsideRisk),
      description: "负收益的波动率",
      type: "volatility"
    },
    {
      name: "索提诺比率",
      value: formatNumber(props.statistics.sortinoRatio, 2),
      description: "考虑下行风险的收益指标",
      type: "ratio"
    }
  ];
});

// 交易统计数据
const tradingData = computed(() => {
  return [
    {
      name: "总交易次数",
      value: props.statistics.totalTrades.toString(),
      description: "策略执行的总交易数",
      type: "count"
    },
    {
      name: "交易胜率",
      value: formatPercentage(props.statistics.tradeWinRate),
      description: "盈利交易占比",
      type: "percentage"
    },
    {
      name: "平均持仓",
      value: `${formatNumber(props.statistics.avgHoldingPeriod, 1)}天`,
      description: "平均持仓时间",
      type: "duration"
    },
    {
      name: "换手率",
      value: formatPercentage(props.statistics.turnover),
      description: "年化换手率",
      type: "percentage"
    }
  ];
});

// 工具函数
const formatPercentage = (value: number) => {
  return `${(value * 100).toFixed(2)}%`;
};

const formatNumber = (value: number, decimals: number) => {
  return value.toFixed(decimals);
};

// 根据数值类型和值获取样式类
const getValueClass = (value: string, type: string) => {
  const num = parseFloat(value.replace("%", ""));

  switch (type) {
    case "return":
      return num >= 0 ? "positive" : "negative";
    case "drawdown":
    case "risk":
      return "negative"; // 回撤和风险指标通常显示为红色
    case "ratio":
      if (type === "ratio") {
        if (num >= 1) return "excellent";
        if (num >= 0.5) return "good";
        return "poor";
      }
      return "";
    case "percentage":
      return num >= 50 ? "positive" : "neutral"; // 胜率等百分比
    case "volatility":
    case "number":
    case "count":
    case "duration":
    default:
      return "neutral";
  }
};

const getDifferenceClass = (difference: string) => {
  const num = parseFloat(difference.replace("%", ""));
  return num > 0 ? "positive" : num < 0 ? "negative" : "neutral";
};

// 事件处理
const onPeriodChange = (period: string) => {
  emit("periodChange", period);
};

const exportStatistics = () => {
  emit("export");
};
</script>

<style scoped>
/* 响应式设计 */
@media (width <= 768px) {
  .statistics-header {
    flex-direction: column;
    gap: 8px;
    align-items: stretch;
  }

  .statistics-controls {
    justify-content: center;
  }
}

.strategy-statistics {
  min-height: 200px;
  padding: 16px;
  margin-bottom: 16px;
  background: var(--el-bg-color);
  border-radius: 8px;
}

.statistics-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-title {
  display: flex;
  align-items: center;
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.title-icon {
  margin-right: 8px;
  color: var(--el-color-primary);
}

.statistics-controls {
  display: flex;
  gap: 8px;
  align-items: center;
}

/* 表格样式 */
:deep(.el-table) {
  font-size: 12px;
}

:deep(.el-table th) {
  font-weight: 600;
  background-color: var(--el-bg-color-page);
}

:deep(.el-table td) {
  padding: 8px 0;
}

/* 数值样式 */
.positive {
  font-weight: 600;
  color: var(--el-color-success);
}

.negative {
  font-weight: 600;
  color: var(--el-color-danger);
}

.neutral {
  color: var(--el-text-color-regular);
}

.excellent {
  font-weight: 600;
  color: var(--el-color-success);
}

.good {
  font-weight: 600;
  color: var(--el-color-warning);
}

.poor {
  font-weight: 600;
  color: var(--el-color-danger);
}

/* 标签页样式 */
:deep(.el-tabs--border-card) {
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
}

:deep(.el-tabs--border-card > .el-tabs__header) {
  margin: 0;
  background-color: var(--el-bg-color-page);
  border-bottom: 1px solid var(--el-border-color);
}

:deep(.el-tabs--border-card > .el-tabs__content) {
  padding: 12px;
}

:deep(.el-tabs__item) {
  height: 32px;
  padding: 0 12px;
  font-size: 12px;
  line-height: 32px;
}

:deep(.el-tabs__item.is-active) {
  color: white;
  background-color: var(--el-color-primary);
  border-radius: 4px 4px 0 0;
}
</style>
