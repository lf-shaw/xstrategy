<template>
  <div class="strategy-parameters">
    <div class="parameters-header">
      <h3 class="section-title">
        <el-icon class="title-icon">
          <Setting />
        </el-icon>
        策略参数
      </h3>
      <div class="header-actions">
        <el-button
          size="small"
          :icon="Setting"
          @click="showAdvancedParams = true"
        >
          更多参数
        </el-button>
        <el-dropdown>
          <el-button size="small" :icon="Operation"> 策略操作 </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="handleFreeze">
                冻结策略
              </el-dropdown-item>
              <el-dropdown-item @click="handleSubmit">
                提交策略
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 紧凑的参数设置 -->
    <div class="parameters-content">
      <!-- 时间范围和运行按钮 -->
      <div class="main-parameters-row">
        <div class="date-range-section">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            :disabled="readonly"
            :disabled-date="disabledDate"
            :shortcuts="shortcuts"
            :clearable="false"
            size="default"
            style="width: 100%"
          />
        </div>

        <div class="run-button-section">
          <el-button
            :type="buttonType"
            :disabled="strategyStatus === 'SUBMITTED'"
            size="large"
            style="width: 100%"
            @click="handleRun"
          >
            <el-icon class="button-icon">
              <VideoPlay />
            </el-icon>
            {{ buttonContent }}
          </el-button>
        </div>
      </div>

      <!-- 进度条 - 独立一行，更细更紧凑 -->
      <div v-if="taskProgress > 0" class="progress-section">
        <el-progress
          :percentage="taskProgress"
          :status="progressStatus"
          :stroke-width="2"
          :show-text="false"
          style="width: 100%"
        />
      </div>
    </div>

    <!-- 高级参数抽屉 -->
    <el-drawer
      v-model="showAdvancedParams"
      title="高级参数设置"
      direction="rtl"
      size="40%"
      :destroy-on-close="false"
      :with-header="true"
      :close-on-click-modal="true"
      :show-close="true"
      class="advanced-params-drawer"
    >
      <template #header>
        <div class="drawer-header">
          <el-icon class="drawer-icon">
            <Setting />
          </el-icon>
          <span>高级参数设置</span>
        </div>
      </template>

      <div class="advanced-params-content">
        <!-- 初始资金 -->
        <div class="advanced-group">
          <h4 class="advanced-group-title">
            <el-icon class="group-icon">
              <Money />
            </el-icon>
            初始资金
          </h4>
          <div class="advanced-group-content">
            <div class="parameter-row">
              <div class="parameter-item">
                <el-input-number
                  v-model="cash"
                  :disabled="readonly"
                  :value-on-clear="10000000"
                  :precision="0"
                  :controls="false"
                  :min="0"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
            </div>
          </div>
        </div>

        <!-- 交易参数详细设置 -->
        <div class="advanced-group">
          <h4 class="advanced-group-title">
            <el-icon class="group-icon">
              <TrendCharts />
            </el-icon>
            交易参数详细设置
          </h4>
          <div class="advanced-group-content">
            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">涨跌停值</label>
                <el-input-number
                  v-model="tradingParams.stop_limit"
                  :disabled="readonly"
                  :precision="2"
                  :step="0.1"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">滑点比例</label>
                <el-input-number
                  v-model="tradingParams.slippage"
                  :disabled="readonly"
                  :precision="2"
                  :step="0.1"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">成交策略</label>
                <el-select
                  v-model="tradingParams.fill_type"
                  :disabled="readonly"
                  placeholder="请选择成交策略"
                  size="default"
                  style="width: 100%"
                >
                  <el-option label="均价成交策略" value="AVG" />
                  <el-option label="开盘价成交策略" value="OPEN" />
                  <el-option label="收盘价成交策略" value="CLOSE" />
                  <el-option label="指数成交策略" value="INDEX" />
                </el-select>
              </div>
            </div>

            <div class="switch-row">
              <div class="switch-item">
                <el-switch
                  v-model="tradingParams.is_t0"
                  :disabled="readonly"
                  size="default"
                />
                <span class="switch-label">T+0 交易</span>
              </div>
              <div class="switch-item">
                <el-switch
                  v-model="tradingParams.shortable"
                  :disabled="readonly"
                  size="default"
                />
                <span class="switch-label">允许做空</span>
              </div>
              <div class="switch-item">
                <el-switch
                  v-model="tradingParams.instant_fill"
                  :disabled="readonly"
                  size="default"
                />
                <span class="switch-label">即刻成交</span>
              </div>
              <div class="switch-item">
                <el-switch
                  v-model="tradingParams.record_daily_position"
                  :disabled="readonly"
                  size="default"
                />
                <span class="switch-label">记录日持仓</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 成本参数 -->
        <div class="advanced-group">
          <h4 class="advanced-group-title">
            <el-icon class="group-icon">
              <Money />
            </el-icon>
            成本参数
          </h4>
          <div class="advanced-group-content">
            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">模型类型</label>
                <el-select
                  v-model="costParams.type"
                  :disabled="readonly"
                  placeholder="请选择模型类型"
                  size="default"
                  style="width: 100%"
                >
                  <el-option label="股票成本模型" value="STOCK" />
                  <el-option label="ETF成本模型" value="ETF" />
                </el-select>
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
            </div>

            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">佣金比例</label>
                <el-input-number
                  v-model="costParams.commission_rate"
                  :disabled="readonly"
                  :precision="5"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">最低佣金</label>
                <el-input-number
                  v-model="costParams.min_commission"
                  :disabled="readonly"
                  :precision="0"
                  :min="0"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">印花税率</label>
                <el-input-number
                  v-model="costParams.tax_rate"
                  :disabled="readonly"
                  :precision="5"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- 保证金参数 -->
        <div class="advanced-group">
          <h4 class="advanced-group-title">
            <el-icon class="group-icon">
              <Lock />
            </el-icon>
            保证金参数
          </h4>
          <div class="advanced-group-content">
            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">模型类型</label>
                <el-select
                  v-model="marginParams.type"
                  :disabled="readonly"
                  placeholder="请选择模型类型"
                  size="default"
                  style="width: 100%"
                >
                  <el-option label="股票保证金模型" value="STOCK" />
                  <el-option label="期货保证金模型" value="FUTURES" />
                </el-select>
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
            </div>

            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">现金利率</label>
                <el-input-number
                  v-model="marginParams.risk_free_rate"
                  :disabled="readonly"
                  :precision="3"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">融资成本</label>
                <el-input-number
                  v-model="marginParams.margin_cash_cost"
                  :disabled="readonly"
                  :precision="3"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">融券成本</label>
                <el-input-number
                  v-model="marginParams.margin_security_cost"
                  :disabled="readonly"
                  :precision="3"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
            </div>

            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">融资比例</label>
                <el-input-number
                  v-model="marginParams.margin_cash_ratio"
                  :disabled="readonly"
                  :precision="3"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">年化因子</label>
                <el-input-number
                  v-model="marginParams.annualization_factor"
                  :disabled="readonly"
                  :min="10"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <label class="parameter-label">多头保证金比率</label>
                <el-input-number
                  v-model="marginParams.margin_ratio_long"
                  :disabled="readonly"
                  :precision="2"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
            </div>

            <div class="parameter-row">
              <div class="parameter-item">
                <label class="parameter-label">空头保证金比率</label>
                <el-input-number
                  v-model="marginParams.margin_ratio_short"
                  :disabled="readonly"
                  :precision="2"
                  :min="0"
                  :max="1"
                  :controls="false"
                  size="default"
                  style="width: 100%"
                />
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
              <div class="parameter-item">
                <!-- 空位 -->
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from "vue";
import {
  Setting,
  Calendar,
  Money,
  TrendCharts,
  Switch,
  Lock,
  VideoPlay,
  Operation
} from "@element-plus/icons-vue";

interface TradingParams {
  is_t0: boolean;
  shortable: boolean;
  instant_fill: boolean;
  record_daily_position: boolean;
  fill_type: string;
  stop_limit: number;
  slippage: number;
}

interface CostParams {
  type: string;
  commission_rate: number;
  min_commission: number;
  tax_rate: number;
}

interface MarginParams {
  type: string;
  risk_free_rate: number;
  margin_cash_cost: number;
  margin_security_cost: number;
  margin_cash_ratio: number;
  margin_ratio_long: number;
  margin_ratio_short: number;
  annualization_factor: number;
}

interface Props {
  since?: string;
  until?: string;
  cash?: number;
  tradingParams?: TradingParams;
  costParams?: CostParams;
  marginParams?: MarginParams;
  readonly?: boolean;
  strategyStatus?: string;
  taskProgress?: number;
  taskStatus?: string;
}

const props = withDefaults(defineProps<Props>(), {
  since: "",
  until: "",
  cash: 10000000,
  tradingParams: () => ({
    is_t0: false,
    shortable: false,
    instant_fill: false,
    record_daily_position: false,
    fill_type: "AVG",
    stop_limit: 0,
    slippage: 0
  }),
  costParams: () => ({
    type: "STOCK",
    commission_rate: 0,
    min_commission: 0,
    tax_rate: 0
  }),
  marginParams: () => ({
    type: "STOCK",
    risk_free_rate: 0,
    margin_cash_cost: 0,
    margin_security_cost: 0,
    margin_cash_ratio: 0,
    margin_ratio_long: 0,
    margin_ratio_short: 0,
    annualization_factor: 0
  }),
  readonly: false,
  strategyStatus: "NEW",
  taskProgress: 0,
  taskStatus: ""
});

const emit = defineEmits<{
  run: [];
  freeze: [];
  submit: [];
  "date-change": [since: string, until: string];
  "cash-change": [cash: number];
  "trading-params-change": [params: TradingParams];
  "cost-params-change": [params: CostParams];
  "margin-params-change": [params: MarginParams];
}>();

// 响应式数据
const dateRange = ref<[Date, Date] | null>(null);
const cash = ref(props.cash);
const tradingParams = ref({ ...props.tradingParams });
const costParams = ref({ ...props.costParams });
const marginParams = ref({ ...props.marginParams });
const showAdvancedParams = ref(false);

// 时间快捷选项
const shortcuts = [
  {
    text: "今天",
    value: () => {
      const today = new Date();
      return [today, today];
    }
  },
  {
    text: "3月前",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 90);
      return [start, end];
    }
  },
  {
    text: "1年前",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 365);
      return [start, end];
    }
  },
  {
    text: "3年前",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 365 * 3);
      return [start, end];
    }
  }
];

// 计算属性
const buttonType = computed(() => {
  switch (props.strategyStatus) {
    case "NEW":
      return "primary";
    case "DRAFT":
      return "warning";
    case "TESTED":
      return "danger";
    default:
      return "default";
  }
});

const buttonContent = computed(() => {
  switch (props.strategyStatus) {
    case "NEW":
      return "运行";
    case "DRAFT":
      return "覆盖运行";
    case "TESTED":
      return "更新运行";
    default:
      return "禁止运行";
  }
});

const progressStatus = computed(() => {
  return props.taskStatus as "success" | "exception" | "warning" | "";
});

// 禁用未来日期
const disabledDate = (time: Date) => {
  return time.getTime() > Date.now();
};

// 事件处理
const handleRun = () => {
  emit("run");
};

const handleFreeze = () => {
  emit("freeze");
};

const handleSubmit = () => {
  emit("submit");
};

// 监听数据变化并发送事件
watch(dateRange, newRange => {
  if (newRange && newRange.length === 2) {
    const since = newRange[0].toISOString().split("T")[0];
    const until = newRange[1].toISOString().split("T")[0];
    emit("date-change", since, until);
  }
});

watch(cash, newCash => {
  emit("cash-change", newCash);
});

watch(
  tradingParams,
  newParams => {
    emit("trading-params-change", newParams);
  },
  { deep: true }
);

watch(
  costParams,
  newParams => {
    emit("cost-params-change", newParams);
  },
  { deep: true }
);

watch(
  marginParams,
  newParams => {
    emit("margin-params-change", newParams);
  },
  { deep: true }
);
</script>

<style scoped>
/* 响应式设计 */
@media (width <= 768px) {
  .main-parameters-row {
    grid-template-columns: 1fr;
  }

  .parameter-row {
    grid-template-columns: 1fr;
  }

  .switch-row {
    grid-template-columns: 1fr;
  }

  .parameters-header {
    flex-direction: column;
    gap: 8px;
    align-items: stretch;
  }

  .header-actions {
    flex-wrap: wrap;
    justify-content: center;
  }
}

/* 更多参数按钮样式 */
.more-parameters-section {
  padding: 16px;
  margin-top: 16px;
  text-align: center;
  background: var(--el-fill-color-light);
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
}

/* 抽屉样式 */
.advanced-params-drawer {
  .drawer-header {
    display: flex;
    align-items: center;
    font-size: 16px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  .drawer-icon {
    margin-right: 8px;
    color: var(--el-color-primary);
  }
}

.advanced-params-content {
  padding: 0;
}

.advanced-group {
  margin-bottom: 24px;
  overflow: hidden;
  background: var(--el-bg-color-page);
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
}

.advanced-group-title {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-light);
}

.advanced-group-content {
  padding: 16px;
}

.strategy-parameters {
  padding: 12px;
  margin-bottom: 16px;
  background: var(--el-bg-color);
  border-radius: 8px;
}

.parameters-header {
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

.header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.parameters-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 主要参数行布局 */
.main-parameters-row {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 16px;
  align-items: center;
}

.date-range-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.run-button-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 进度条样式 */
.progress-section {
  padding: 0 4px;
  margin-top: 8px;
}

.parameter-group {
  overflow: hidden;
  background: var(--el-bg-color-page);
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
}

.group-header {
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-light);
}

.group-title {
  display: flex;
  align-items: center;
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.group-icon {
  margin-right: 8px;
  color: var(--el-color-primary);
}

.group-content {
  padding: 16px;
}

.parameter-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.parameter-row:last-child {
  margin-bottom: 0;
}

.parameter-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.parameter-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.switch-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.switch-row:last-child {
  margin-bottom: 0;
}

.switch-item {
  display: flex;
  gap: 8px;
  align-items: center;
}

.switch-label {
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.parameters-actions {
  padding-top: 16px;
  margin-top: 16px;
  border-top: 1px solid var(--el-border-color-light);
}

.button-icon {
  margin-right: 8px;
}
</style>
