<script setup lang="ts">
import { onMounted, reactive, ref, watch, onUnmounted, computed } from "vue";
import { useRoute } from "vue-router";
import splitpane, { ContextProps } from "@/components/ReSplitPane";

import {
  Setting as SettingIcon,
  Tools as ToolsIcon,
  InfoFilled,
  Share,
  Operation
} from "@element-plus/icons-vue";

import CodeMirrorEditor from "./components/CodeMirrorEditor.vue";
import StrategyStatistics from "./components/StrategyStatistics.vue";
import StrategyPerformance from "./components/StrategyPerformance.vue";
import StrategyParameters from "./components/StrategyParameters.vue";

import {
  freezeStrategy,
  getLatestStrategyTask,
  getStrategyResult,
  getStrategyStatus,
  loadStrategy,
  resumeStrategy,
  runStrategy,
  saveStrategy,
  StrategyRequestWithId,
  StrategyResumeRequest,
  StrategyRunRequest,
  StrategyTaskRunner,
  submitStrategy,
  type StrategyResult
} from "@/api/strategy";
import { message } from "@/utils/message";
import _ from "lodash";
import { useStrategy } from "./hook";
import { getToken } from "@/utils/auth";

defineOptions({
  name: "StrategyEditor"
});
const route = useRoute();

const {
  strategy,
  trading_params,
  margin_params,
  cost_params,
  resizeChart,
  plot_strategy_nav,
  navChartRef
} = useStrategy();

// 业绩统计数据
const statisticsData = ref({
  totalReturn: 0,
  annualReturn: 0,
  annualVolatility: 0,
  maxDrawdown: 0,
  maxDrawdownDays: 0,
  sharpeRatio: 0,
  informationRatio: 0,
  alpha: 0,
  winRate: 0,
  avgReturn: 0,
  returnStd: 0,
  skewness: 0,
  var95: 0,
  cvar95: 0,
  downsideRisk: 0,
  sortinoRatio: 0,
  totalTrades: 0,
  tradeWinRate: 0,
  avgHoldingPeriod: 0,
  turnover: 0
});

const benchmarkStatistics = ref({
  totalReturn: 0,
  annualReturn: 0,
  maxDrawdown: 0,
  sharpeRatio: 0
});

const statisticsLoading = ref(false);

// 策略表现组件引用
const strategyPerformanceRef = ref();

const editor_initialied = ref(false);
const editor_content = ref("");
const content_when_saved = ref("");
const editor_theme = ref("vs-dark");

const strategy_name = ref("");
const strategy_id = ref(-1);
const strategy_status = ref("");
const new_start = ref(false);
const cash = ref(10000000);
const since = ref("");
const until = ref("");

let result: StrategyResult = null;
let socket: WebSocket = null;

onMounted(async () => {
  // 添加键盘事件监听器，检测 Ctrl+S 保存
  window.addEventListener("keydown", handleKeydown);

  const id = route.query.id as string;
  const name = route.query.name as string;
  strategy_status.value = route.query.status as string;

  // 等待子组件挂载完成
  watch(editor_initialied, async newVal => {
    if (newVal) {
      const idx = parseInt(id);

      const request = reactive({ id: 0 });
      request.id = idx;
      await loadStrategy(request).then(res => {
        if (res) {
          editor_content.value = formatCode(res.content);
          content_when_saved.value = editor_content.value;
          strategy_name.value = name;
          strategy_id.value = idx;

          Object.assign(strategy, { ...res.strategy });
          Object.assign(trading_params, { ...res.trading_params });
          Object.assign(margin_params, { ...res.margin_params });
          Object.assign(cost_params, { ...res.cost_params });

          strategy_status.value = res.strategy.status;
          if (
            strategy_status.value === "TESTED" ||
            strategy_status.value === "SUBMITTED"
          )
            cash.value = res.cash;

          if (res.since) since.value = res.since;
          if (res.until) until.value = res.until;
        }
      });

      await connectWebsockets(idx, true);
    }
  });

  // 初始化业绩统计数据（模拟数据）
  initializeStatisticsData();
});

onUnmounted(async () => {
  socket.close();
});

const buttonType = computed(() => {
  switch (strategy_status.value) {
    case "NEW":
      return "primary"; // 蓝色
    case "DRAFT":
      return "warning"; // 黄色
    case "TESTED":
      return "danger"; // 红色
    default:
      return "default"; // 默认颜色
  }
});

const readonly_mode = computed(() => {
  switch (strategy_status.value) {
    case "NEW":
      return false;
    case "DRAFT":
      return false;
    case "TESTED":
      return true;
    default:
      return true;
  }
});
const buttonContent = computed(() => {
  switch (strategy_status.value) {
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

function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms));
}
async function connectWebsockets(id: number, load_latest: boolean = false) {
  const token = getToken();
  socket = new WebSocket(`/ws/strategy/${id}?token=${token.access_token}`);

  // 连接时发送消息
  socket.onopen = () => {
    console.log("WebSocket connection opened");
  };

  // 接收到服务器消息时
  socket.onmessage = async event => {
    const data: string = event.data;

    // 如果消息为空，标明服务器并没有存储当前策略的状态
    if (data) {
      const res: StrategyTaskRunner = JSON.parse(event.data);

      task_progress.value = res.progress;

      if (res.status === "FAILED") {
        task_status.value = "exception";
        if (task_progress.value == 0) task_progress.value = 100;

        message(`运行失败 ${res.message}`, {
          type: "error",
          duration: 0,
          showClose: true
        });

        socket.close();
      } else if (res.status === "FINISHED") {
        task_status.value = "success";

        if (new_start.value) {
          message(`运行成功`, { type: "success" });
          new_start.value = false;
        } else {
          message(`加载成功`, { type: "success" });
        }
        socket.close();

        // 读取策略状态
        await getStrategyStatus(strategy_id.value)
          .then(res => {
            strategy_status.value = res;
          })
          .catch(error => {
            message(`读取最新状态失败`, { type: "warning" });
          });

        // 读取策略结果
        await getStrategyResult(strategy_id.value)
          .then(res => {
            if (res) {
              if (res.pnls.length > 0) {
                since.value = res.pnls[0].dt;
                until.value = res.pnls[res.pnls.length - 1].dt;
              }

              result = res;
              plot_strategy_nav(res.pnls);
            }
          })
          .catch();
      } else {
        await sleep(2000); // 暂停两秒
        socket.send(""); // 再次发送请求
      }
    } else {
      // 是否加载最新结果
      if (load_latest) {
        // 读取最新状态
        await getLatestStrategyTask(id)
          .then(res => {
            if (res && res.status === "FINISHED") {
              task_progress.value = 100;
              task_status.value = "success";
            }
          })
          .catch(_ => {
            message(`读取最新状态失败`, { type: "warning" });
          });

        // 读取策略结果
        await getStrategyResult(id)
          .then(res => {
            if (res) {
              if (res.pnls.length > 0) {
                since.value = res.pnls[0].dt;
                until.value = res.pnls[res.pnls.length - 1].dt;
              }

              result = res;
              plot_strategy_nav(res.pnls);
            }
          })
          .catch();

        message(`加载成功`, { type: "success" });
      }

      socket.close(); // 关闭 WebSocket
    }

    // 不再发送请求
  };

  socket.onerror = error => {
    console.error("WebSocket error:", error);
  };

  socket.onclose = () => {
    console.log("WebSocket connection closed");
  };
}

const handleEditorMounted = () => {
  editor_initialied.value = true;
};

const settingLR: ContextProps = reactive({
  minPercent: 35,
  defaultPercent: 65,
  split: "vertical"
});

const handleContentChanged = newContent => {
  editor_content.value = newContent;
};

const toggleTheme = () => {
  editor_theme.value = editor_theme.value === "vs-dark" ? "vs" : "vs-dark";
};

// 去掉每行尾部的空格，并将超过三行的空行缩减到两行
function formatCode(input: string): string {
  // 按照换行符分割成行
  let lines = input.split(/\r?\n/);

  // 去掉每行尾部的空格
  lines = lines.map(line => line.replace(/\s+$/, ""));

  // 确保中间连续空行不超过两个
  let resultLines: string[] = [];
  let emptyLineCount = 0;

  for (const line of lines) {
    if (line === "") {
      emptyLineCount++;
      if (emptyLineCount <= 2) {
        resultLines.push(line);
      }
    } else {
      emptyLineCount = 0;
      resultLines.push(line);
    }
  }

  // 确保最后的空行数量为1个
  if (resultLines[resultLines.length - 1] !== "") {
    resultLines.push("");
  }

  // 移除多余的空行
  while (resultLines.length > 1 && resultLines[resultLines.length - 2] === "") {
    resultLines.pop();
  }

  // 重新合并成一个字符串
  return resultLines.join("\n");
}

const saveFile = async () => {
  editor_content.value = formatCode(editor_content.value);

  if (
    editor_content.value &&
    content_when_saved.value !== editor_content.value
  ) {
    const request = reactive({
      id: strategy_id.value,
      content: editor_content.value
    });
    await saveStrategy(request)
      .then(res => {
        if (res) {
          if (res.formatted) {
            message(`保存并格式化策略成功`, {
              type: "success"
            });
            editor_content.value = res.content;
            content_when_saved.value = res.content;
          } else {
            message(`保存策略成功，代码存在错误<br><br>${res.content}`, {
              type: "warning",
              duration: 5000,
              dangerouslyUseHTMLString: true,
              center: true
            });

            content_when_saved.value = editor_content.value;
          }
        } else {
          message(`保存策略失败`, {
            type: "error"
          });
        }
      })
      .catch(error => {
        if (error.response) {
          message(
            `保存策略失败 ${
              error.response.data.detail.reason
                ? error.response.data.detail.reason
                : error.response.data.detail
            }`,
            {
              type: "error"
            }
          );
        } else {
          message(`保存策略失败 ${error.message}`, {
            type: "error"
          });
        }
      });
  }
};

// 创建一个节流函数，每 500 毫秒最多触发一次
const throttledsaveFile = _.throttle(saveFile, 1500);
const handleKeydown = event => {
  if (event.ctrlKey && (event.key === "s" || event.key === "S")) {
    event.preventDefault();
    throttledsaveFile();
  }
};

// 时间快捷键
const shortcuts = [
  {
    text: "今天",
    value: new Date()
  },
  {
    text: "3月前",
    value: () => {
      const date = new Date();
      date.setTime(date.getTime() - 3600 * 1000 * 24 * 90);
      return date;
    }
  },
  {
    text: "1年前",
    value: () => {
      const date = new Date();
      date.setTime(date.getTime() - 3600 * 1000 * 24 * 365);
      return date;
    }
  },
  {
    text: "3年前",
    value: () => {
      const date = new Date();
      date.setTime(date.getTime() - 3600 * 1000 * 24 * 365 * 3);
      return date;
    }
  },
  {
    text: "5年前",
    value: () => {
      const date = new Date();
      date.setTime(date.getTime() - 3600 * 1000 * 24 * 365 * 5);
      return date;
    }
  },
  {
    text: "10年前",
    value: () => {
      const date = new Date();
      date.setTime(date.getTime() - 3600 * 1000 * 24 * 365 * 10);
      return date;
    }
  }
];

const disabledDate = (time: Date) => {
  return time.getTime() > Date.now();
};

const task_progress = ref(0);
const task_status = ref(null); // 'success' | 'exception' | 'warning'

async function onClickRun() {
  if (strategy_status.value == "TESTED") await resume_strategy();
  else await run_strategy();
}
// 运行策略
async function run_strategy() {
  if (!strategy_id.value) {
    message(`策略 id 缺失`, {
      type: "error"
    });
  }

  const request: StrategyRunRequest = {
    id: strategy_id.value,
    since: since.value === null ? "" : since.value,
    until: until.value === null ? "" : until.value,
    init_cash: cash.value === null ? 10000000 : cash.value,
    trading_params: trading_params,
    margin_params: margin_params,
    cost_params: cost_params
  };

  // 先保存
  await saveFile()
    .then(async _ => {
      await runStrategy(request)
        .then(async _ => {
          message(`策略任务启动成功`, {
            type: "success"
          });

          task_progress.value = 0;
          task_status.value = null;
          new_start.value = true;

          await connectWebsockets(strategy_id.value);
        })
        .catch(error => {
          if (error.response) {
            message(
              `运行策略失败 ${
                error.response.data.detail.reason
                  ? error.response.data.detail.reason
                  : error.response.data.detail
              }`,
              {
                type: "error"
              }
            );
          } else {
            message(`运行策略失败 ${error.message}`, {
              type: "error"
            });
          }
        });
    })
    .catch();
}

// 继续运行策略
async function resume_strategy() {
  const request: StrategyResumeRequest = {
    id: strategy_id.value
  };
  resumeStrategy(request)
    .then(async _ => {
      message(`策略任务启动成功`, {
        type: "success"
      });

      task_progress.value = 0;
      task_status.value = null;
      new_start.value = true;

      // await start_task_progress_updater();
      await connectWebsockets(strategy_id.value);
    })
    .catch(error => {
      if (error.response) {
        message(
          `继续运行策略失败 ${
            error.response.data.detail.reason
              ? error.response.data.detail.reason
              : error.response.data.detail
          }`,
          {
            type: "error"
          }
        );
      } else {
        message(`继续运行策略失败 ${error.message}`, {
          type: "error"
        });
      }
    });
}

// 冻结策略
async function freeze_strategy() {
  const request: StrategyRequestWithId = {
    id: strategy_id.value
  };

  await freezeStrategy(request)
    .then(res => {
      strategy_status.value = res.status;
    })
    .catch(error => {
      if (error.response) {
        message(
          `冻结策略失败 ${
            error.response.data.detail.reason
              ? error.response.data.detail.reason
              : error.response.data.detail
          }`,
          {
            type: "error"
          }
        );
      } else {
        message(`冻结策略失败 ${error.message}`, {
          type: "error"
        });
      }
    });
}

// 提交策略
async function submit_strategy() {
  const request: StrategyRequestWithId = {
    id: strategy_id.value
  };

  await submitStrategy(request)
    .then(res => {
      strategy_status.value = res.status;
    })
    .catch(error => {
      if (error.response) {
        message(
          `提交策略失败 ${
            error.response.data.detail.reason
              ? error.response.data.detail.reason
              : error.response.data.detail
          }`,
          {
            type: "error"
          }
        );
      } else {
        message(`提交策略失败 ${error.message}`, {
          type: "error"
        });
      }
    });
}

// 业绩统计相关事件处理
const handleStatisticsPeriodChange = (period: string) => {
  console.log("统计周期变化:", period);
  // 这里可以根据周期重新计算统计数据
};

const handleStatisticsExport = () => {
  console.log("导出统计数据");
  // 这里可以实现数据导出功能
};

// 策略表现相关事件处理
const handlePerformanceExport = (type: string) => {
  console.log("导出策略表现图表:", type);
  // 这里可以实现图表导出功能
};

// 处理面板大小变化
const handlePanelResize = () => {
  // 调用原有的图表调整方法
  resizeChart();

  // 调用策略表现组件的图表调整方法
  if (strategyPerformanceRef.value) {
    strategyPerformanceRef.value.resizeCharts();
  }
};

const handleDateChange = (sinceValue: string, untilValue: string) => {
  since.value = sinceValue;
  until.value = untilValue;
};

const handleCashChange = (newCash: number) => {
  cash.value = newCash;
};

const handleTradingParamsChange = (params: any) => {
  Object.assign(trading_params, params);
};

const handleCostParamsChange = (params: any) => {
  Object.assign(cost_params, params);
};

const handleMarginParamsChange = (params: any) => {
  Object.assign(margin_params, params);
};

// 初始化业绩统计数据
const initializeStatisticsData = () => {
  // 模拟策略统计数据
  statisticsData.value = {
    totalReturn: 0.15,
    annualReturn: 0.12,
    annualVolatility: 0.18,
    maxDrawdown: 0.08,
    maxDrawdownDays: 15,
    sharpeRatio: 0.67,
    informationRatio: 0.45,
    alpha: 0.03,
    winRate: 0.58,
    avgReturn: 0.0008,
    returnStd: 0.012,
    skewness: -0.2,
    var95: -0.025,
    cvar95: -0.035,
    downsideRisk: 0.015,
    sortinoRatio: 0.8,
    totalTrades: 156,
    tradeWinRate: 0.62,
    avgHoldingPeriod: 5.2,
    turnover: 2.3
  };

  // 模拟基准统计数据
  benchmarkStatistics.value = {
    totalReturn: 0.08,
    annualReturn: 0.06,
    maxDrawdown: 0.12,
    sharpeRatio: 0.33
  };
};
</script>

<template>
  <div>
    <div class="split-pane">
      <splitpane :splitSet="settingLR" @resize="handlePanelResize">
        <!-- #paneL 表示指定该组件为左侧面板 -->
        <template #paneL>
          <CodeMirrorEditor
            v-model="editor_content"
            :fontSize="16"
            :suggestFontSize="16"
            :lineNumbersMinChars="2"
            :readOnly="readonly_mode"
            @contentChanged="handleContentChanged"
            @initialized="handleEditorMounted"
          />
        </template>
        <!-- #paneR 表示指定该组件为右侧面板 -->
        <template #paneR>
          <div class="right-panel">
            <!-- 策略参数组件 -->
            <StrategyParameters
              :since="since"
              :until="until"
              :cash="cash"
              :trading-params="trading_params"
              :cost-params="cost_params"
              :margin-params="margin_params"
              :readonly="readonly_mode"
              :strategy-status="strategy_status"
              :task-progress="task_progress"
              :task-status="task_status"
              @run="onClickRun"
              @freeze="freeze_strategy"
              @submit="submit_strategy"
              @date-change="handleDateChange"
              @cash-change="handleCashChange"
              @trading-params-change="handleTradingParamsChange"
              @cost-params-change="handleCostParamsChange"
              @margin-params-change="handleMarginParamsChange"
            />

            <!-- 策略表现组件 -->
            <StrategyPerformance
              ref="strategyPerformanceRef"
              :data="[]"
              :benchmark="[]"
              @export="handlePerformanceExport"
            />

            <!-- 业绩统计组件 -->
            <StrategyStatistics
              :statistics="statisticsData"
              :benchmark-data="benchmarkStatistics"
              :loading="statisticsLoading"
              @period-change="handleStatisticsPeriodChange"
              @export="handleStatisticsExport"
            />
          </div>
        </template>
      </splitpane>
    </div>
  </div>
</template>

<style scoped>
.split-pane {
  position: relative;
  width: 100%;
  height: calc(100vh - 130px);

  .dv-a {
    width: 100%;
    margin-right: 10px;
    margin-bottom: 20px;
  }

  .dv-b {
    width: 100%;
    margin-left: 20px;
  }
}

.demo-tabs > .el-tabs__content {
  padding: 32px;
  font-size: 32px;
  font-weight: 600;
  color: #6b778c;
}

.el-tabs--right .el-tabs__content,
.el-tabs--left .el-tabs__content {
  height: 100%;
}

.tabs-container {
  display: flex;
  justify-content: space-between;
}

.el-tabs {
  flex-grow: 1;
}

.right-logs-controls {
  position: relative;
  top: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  margin-left: 5px;
  font-size: small;
}

.demo-progress .el-progress--line {
  display: flex;
  width: 100%;
}

.item_header {
  display: flex;
  width: 100%;
  padding-bottom: 15px;
}

.item_title {
  min-width: 95px;
  height: 29px;
  font-family: DIN, sans-serif;
  font-size: 15px;
  font-weight: 300;
}

.switch-grid {
  display: float;
  flex-direction: column;
  gap: 10px; /* 行间距，可以根据需要调整 */
  margin-top: 30px;
}

.switch-row {
  display: flex;
  gap: 10px; /* 列间距，可以根据需要调整 */
}

.chart_box {
  position: absolute;
  width: 100%;
  height: 100%;
  margin: 0;
  margin-top: 0;
}
</style>

<style lang="scss" scoped>
// 高级参数抽屉样式
:deep(.advanced-params-drawer) {
  .el-drawer__header {
    padding: 20px;
    margin-bottom: 0;
    border-bottom: 1px solid #334155;

    .el-drawer__title {
      font-weight: 600;
      color: #f8fafc;
    }
  }
}

/* 右侧面板样式 */
.right-panel {
  height: 100%;
  padding: 0 16px 16px;
  overflow-y: auto;
}

.parameter-section {
  padding-top: 0;
  margin-bottom: 24px;
  border-radius: 8px;

  .section-title {
    margin: 0 0 16px;
    font-size: 15px;
    letter-spacing: 0.5px;
  }

  .parameter-grid {
    display: grid;
    gap: 16px;
    margin-bottom: 20px;
  }

  .parameter-item {
    display: flex;

    .parameter-label {
      display: block;
      margin-bottom: 8px;
      font-size: 13px;
      color: #718096;
    }
  }
}
</style>
