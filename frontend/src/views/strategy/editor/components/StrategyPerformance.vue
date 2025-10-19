<template>
  <div class="strategy-performance">
    <div class="performance-header">
      <h3 class="section-title">
        <el-icon class="title-icon">
          <TrendCharts />
        </el-icon>
        策略表现
      </h3>
      <div class="performance-controls">
        <el-button size="small" :icon="ZoomIn" @click="openFullscreenChart">
          查看大图
        </el-button>
        <el-button size="small" :icon="Download" @click="exportChart">
          导出
        </el-button>
      </div>
    </div>

    <!-- 合并图表 -->
    <div class="chart-container-wrapper">
      <div
        ref="navChartRef"
        class="chart-container"
        :style="{ height: chartHeight + 'px' }"
      />
    </div>

    <!-- 全屏图表自定义窗口 -->
    <CustomWindow
      v-model:visible="fullscreenVisible"
      title="策略表现"
      @resize="onWindowResize"
    >
      <div ref="fullscreenContainerRef" class="fullscreen-chart-container">
        <!-- 图表控制面板 -->
        <div class="chart-controls">
          <div class="control-group">
            <label>时间范围：</label>
            <el-date-picker
              v-model="fullscreenDateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              size="small"
              @change="handleFullscreenDateChange"
            />
          </div>
          <div class="control-group">
            <el-button
              size="small"
              :icon="Download"
              @click="exportFullscreenChart"
            >
              导出图表
            </el-button>
          </div>
        </div>

        <!-- 主图表区域 -->
        <div class="main-chart-area">
          <div ref="fullscreenChartRef" class="fullscreen-chart" />
        </div>

        <!-- 图表信息面板 -->
        <div class="chart-info-panel">
          <div class="info-item">
            <span class="info-label">当前净值：</span>
            <span class="info-value nav-value">{{
              currentNav.toFixed(4)
            }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">最大回撤：</span>
            <span class="info-value drawdown-value"
              >{{ maxDrawdownValue.toFixed(2) }}%</span
            >
          </div>
          <div class="info-item">
            <span class="info-label">累计收益：</span>
            <span class="info-value return-value"
              >{{ totalReturnValue.toFixed(2) }}%</span
            >
          </div>
          <div class="info-item">
            <span class="info-label">夏普比率：</span>
            <span class="info-value sharpe-value">{{
              sharpeRatioValue.toFixed(2)
            }}</span>
          </div>
        </div>
      </div>
    </CustomWindow>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from "vue";
import { TrendCharts, Download, ZoomIn } from "@element-plus/icons-vue";
import { useECharts, useDark } from "@pureadmin/utils";
import type { EChartsOption } from "echarts";
import CustomWindow from "./CustomWindow.vue";

interface PerformanceData {
  date: string;
  nav: number;
  return: number;
  benchmark?: number;
}

const props = defineProps<{
  data: PerformanceData[];
  benchmark?: PerformanceData[];
  loading?: boolean;
}>();

const emit = defineEmits<{
  export: [type: string];
  timeRangeChange: [start: string, end: string];
}>();

// 暴露给父组件的方法
const resizeCharts = () => {
  nextTick(() => {
    resizeNav();
  });
};

defineExpose({
  resizeCharts
});

// 图表相关
const navChartRef = ref<HTMLDivElement>();
const fullscreenChartRef = ref<HTMLDivElement>();
const chartHeight = ref(300);

// 全屏图表相关
const fullscreenVisible = ref(false);
const fullscreenDateRange = ref<[Date, Date] | null>(null);
const fullscreenChartType = ref("combined");
const fullscreenDataDensity = ref("daily");
const fullscreenContainerRef = ref<HTMLDivElement>();

// 监听窗口大小变化
const onWindowResize = (size: { width: number; height: number }) => {
  console.log("窗口大小变化:", size);
  // 延迟更新图表，确保DOM已更新
  nextTick(() => {
    setTimeout(() => {
      // 强制重新渲染图表以适应新的容器大小
      updateFullscreenChart();
      resizeFullscreen();
    }, 100);
  });
};

// 图表信息数据
const currentNav = ref(1.2345);
const maxDrawdownValue = ref(-8.45);
const totalReturnValue = ref(23.45);
const sharpeRatioValue = ref(1.85);

const { setOptions: setNavOptions, resize: resizeNav } =
  useECharts(navChartRef);
const { setOptions: setFullscreenOptions, resize: resizeFullscreen } =
  useECharts(fullscreenChartRef);

// 主题检测
const { isDark } = useDark();

// 全屏图表标题
const fullscreenTitle = computed(() => {
  return "策略表现";
});

// 合并图表配置
const getCombinedChartOptions = (): EChartsOption => {
  const isDarkMode = isDark.value;
  const mockData = generateMockData();

  return {
    backgroundColor: isDarkMode ? "#1a1a1a" : "#ffffff",
    tooltip: {
      trigger: "axis",
      axisPointer: {
        type: "cross",
        crossStyle: {
          color: "#999"
        }
      },
      backgroundColor: isDarkMode ? "#2d2d30" : "#ffffff",
      borderColor: isDarkMode ? "#3c3c3c" : "#e4e7ed",
      textStyle: {
        color: isDarkMode ? "#ffffff" : "#333333"
      },
      formatter: (params: any) => {
        const data = params[0];
        const navData = params.find((p: any) => p.seriesName === "策略净值");
        const benchmarkData = params.find(
          (p: any) => p.seriesName === "基准净值"
        );
        const drawdownData = params.find(
          (p: any) => p.seriesName === "最大回撤"
        );

        let tooltip = `<div style="font-weight: bold; margin-bottom: 8px;">${data.axisValue}</div>`;
        if (navData) {
          tooltip += `<div style="color: #ff6b6b; margin: 4px 0;">
            <span style="display: inline-block; width: 10px; height: 10px; background: #ff6b6b; border-radius: 50%; margin-right: 8px;"></span>
            策略净值: ${navData.value.toFixed(4)}
          </div>`;
        }
        if (benchmarkData) {
          tooltip += `<div style="color: #4ecdc4; margin: 4px 0;">
            <span style="display: inline-block; width: 10px; height: 10px; background: #4ecdc4; border-radius: 50%; margin-right: 8px;"></span>
            基准净值: ${benchmarkData.value.toFixed(4)}
          </div>`;
        }
        if (drawdownData) {
          tooltip += `<div style="color: #ffa726; margin: 4px 0;">
            <span style="display: inline-block; width: 10px; height: 10px; background: #ffa726; border-radius: 50%; margin-right: 8px;"></span>
            回撤: ${drawdownData.value.toFixed(2)}%
          </div>`;
        }
        return tooltip;
      }
    },
    legend: {
      data: ["策略净值", "基准净值", "最大回撤"],
      top: 10,
      left: "center",
      textStyle: {
        color: isDarkMode ? "#ffffff" : "#333333"
      }
    },
    grid: {
      left: "5%",
      right: "6%", // 减少右边距，减少空白
      bottom: "15%", // 减少底部边距，减少空白
      top: "15%",
      containLabel: true
    },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: mockData.dates,
      axisLine: {
        lineStyle: {
          color: isDarkMode ? "#666666" : "#cccccc"
        }
      },
      axisLabel: {
        color: isDarkMode ? "#ffffff" : "#333333"
      },
      splitLine: {
        show: false
      }
    },
    yAxis: [
      {
        type: "value",
        name: "净值",
        position: "left",
        nameLocation: "middle",
        nameGap: 40, // 统一Y轴标题距离
        axisLine: {
          show: true,
          lineStyle: {
            color: "#ff6b6b"
          }
        },
        axisLabel: {
          color: "#ff6b6b",
          formatter: "{value}"
        },
        splitLine: {
          lineStyle: {
            color: isDarkMode ? "#333333" : "#f0f0f0",
            type: "dashed"
          }
        }
      },
      {
        type: "value",
        name: "回撤(%)",
        position: "right",
        nameLocation: "middle",
        nameGap: 40, // 适当增加右轴标题距离，提高可读性
        axisLine: {
          show: true,
          lineStyle: {
            color: "#ffa726"
          }
        },
        axisLabel: {
          color: "#ffa726",
          formatter: "{value}%"
        },
        splitLine: {
          show: false
        }
      }
    ],
    series: [
      {
        name: "策略净值",
        type: "line",
        yAxisIndex: 0,
        data: mockData.navData,
        smooth: true,
        lineStyle: {
          color: "#ff6b6b",
          width: 3
        },
        areaStyle: {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              {
                offset: 0,
                color: "rgba(255, 107, 107, 0.3)"
              },
              {
                offset: 1,
                color: "rgba(255, 107, 107, 0.05)"
              }
            ]
          }
        },
        markPoint: {
          data: [
            {
              type: "max",
              name: "最高净值",
              symbol: "circle",
              symbolSize: 8,
              itemStyle: {
                color: "#ff6b6b"
              },
              label: {
                show: true,
                position: "top",
                formatter: function (params: any) {
                  return params.value.toFixed(4);
                },
                color: "#ff6b6b",
                fontSize: 12,
                fontWeight: "bold"
              }
            }
          ]
        }
      },
      {
        name: "基准净值",
        type: "line",
        yAxisIndex: 0,
        data: mockData.benchmarkData,
        smooth: true,
        lineStyle: {
          color: "#4ecdc4",
          width: 2
        }
      },
      {
        name: "最大回撤",
        type: "line",
        yAxisIndex: 1,
        data: mockData.drawdownData,
        smooth: true,
        lineStyle: {
          color: "#ffa726",
          width: 2,
          type: "dashed"
        },
        markPoint: {
          data: [
            {
              type: "min",
              name: "最大回撤",
              symbol: "circle",
              symbolSize: 8,
              itemStyle: {
                color: "#ffa726"
              },
              label: {
                show: false // 隐藏最大回撤的标签，避免重叠
              }
            }
          ]
        }
      }
    ],
    dataZoom: [
      {
        type: "inside",
        start: 0,
        end: 100
      },
      {
        type: "slider",
        start: 0,
        end: 100,
        height: 30,
        bottom: 10,
        handleStyle: {
          color: isDarkMode ? "#666666" : "#cccccc"
        },
        textStyle: {
          color: isDarkMode ? "#ffffff" : "#333333"
        }
      }
    ],
    brush: {
      toolbox: ["lineX", "clear"],
      xAxisIndex: 0
    },
    toolbox: {
      feature: {
        dataZoom: {
          yAxisIndex: "none"
        },
        restore: {},
        saveAsImage: {
          name: "策略表现图表"
        }
      },
      right: 20,
      top: 20
    }
  };
};

// 生成模拟数据
const generateMockData = () => {
  const dates = [];
  const navData = [];
  const benchmarkData = [];
  const drawdownData = [];

  // 生成从2022年11月到2025年2月的数据
  const startDate = new Date("2022-11-01");
  const endDate = new Date("2025-02-21");
  const currentDate = new Date(startDate);

  let navValue = 1.0;
  let benchmarkValue = 1.0;
  let maxNav = 1.0;

  while (currentDate <= endDate) {
    const dateStr = currentDate.toISOString().split("T")[0];
    dates.push(dateStr);

    // 模拟净值波动（参考图片中的趋势）
    const randomFactor = (Math.random() - 0.5) * 0.02; // ±1%的随机波动
    const trendFactor = currentDate < new Date("2023-06-01") ? 0.01 : -0.005; // 前期上涨，后期下跌

    navValue *= 1 + randomFactor + trendFactor;
    benchmarkValue *= 1 + (Math.random() - 0.5) * 0.01; // 基准波动较小

    navData.push(navValue);
    benchmarkData.push(benchmarkValue);

    // 计算回撤
    if (navValue > maxNav) {
      maxNav = navValue;
    }
    const drawdown = (maxNav - navValue) / maxNav;
    drawdownData.push(drawdown);

    currentDate.setDate(currentDate.getDate() + 1);
  }

  return {
    dates,
    navData,
    benchmarkData,
    drawdownData
  };
};

const mockData = generateMockData();

// 计算指标
const totalReturn = computed(() => {
  if (!props.data.length) return 0;
  const first = props.data[0].nav;
  const last = props.data[props.data.length - 1].nav;
  return (last - first) / first;
});

const annualReturn = computed(() => {
  if (!props.data.length) return 0;
  const days = props.data.length;
  const years = days / 365;
  return Math.pow(1 + totalReturn.value, 1 / years) - 1;
});

const maxDrawdown = computed(() => {
  if (!props.data.length) return 0;
  let maxNav = props.data[0].nav;
  let maxDrawdown = 0;

  for (const item of props.data) {
    if (item.nav > maxNav) {
      maxNav = item.nav;
    }
    const drawdown = (maxNav - item.nav) / maxNav;
    if (drawdown > maxDrawdown) {
      maxDrawdown = drawdown;
    }
  }
  return maxDrawdown;
});

const sharpeRatio = computed(() => {
  if (!props.data.length) return 0;
  const returns = props.data.map((item, index) => {
    if (index === 0) return 0;
    return (item.nav - props.data[index - 1].nav) / props.data[index - 1].nav;
  });

  const avgReturn = returns.reduce((sum, r) => sum + r, 0) / returns.length;
  const variance =
    returns.reduce((sum, r) => sum + Math.pow(r - avgReturn, 2), 0) /
    returns.length;
  const stdDev = Math.sqrt(variance);

  return stdDev > 0 ? avgReturn / stdDev : 0;
});

// 计算回撤数据
const drawdownData = computed(() => {
  if (!props.data.length) return [];

  let maxNav = props.data[0].nav;
  const drawdowns = [];

  for (const item of props.data) {
    if (item.nav > maxNav) {
      maxNav = item.nav;
    }
    const drawdown = (maxNav - item.nav) / maxNav;
    drawdowns.push({
      date: item.date,
      drawdown: drawdown
    });
  }

  return drawdowns;
});

// 计算收益分布数据
const returnsDistribution = computed(() => {
  if (!props.data.length) return [];

  const returns = props.data.map((item, index) => {
    if (index === 0) return 0;
    return (item.nav - props.data[index - 1].nav) / props.data[index - 1].nav;
  });

  // 按收益率区间分组
  const bins = {};
  returns.forEach(ret => {
    const bin = Math.floor((ret * 100) / 2) * 2; // 每2%一个区间
    bins[bin] = (bins[bin] || 0) + 1;
  });

  return Object.entries(bins).map(([range, count]) => ({
    range: `${range}%`,
    count
  }));
});

// 指标数据
const metricsData = computed(() => {
  return [
    {
      name: "总收益率",
      value: formatPercentage(totalReturn.value),
      benchmark: formatPercentage(props.benchmark?.[0]?.nav || 0),
      difference: formatPercentage(
        totalReturn.value - (props.benchmark?.[0]?.nav || 0)
      ),
      type: "return"
    },
    {
      name: "年化收益率",
      value: formatPercentage(annualReturn.value),
      benchmark: formatPercentage(
        (props.benchmark?.[props.benchmark.length - 1]?.nav || 1) - 1
      ),
      difference: formatPercentage(
        annualReturn.value -
          ((props.benchmark?.[props.benchmark.length - 1]?.nav || 1) - 1)
      ),
      type: "return"
    },
    {
      name: "最大回撤",
      value: formatPercentage(maxDrawdown.value),
      benchmark: "0.00%", // 基准通常没有回撤数据
      difference: formatPercentage(maxDrawdown.value),
      type: "drawdown"
    },
    {
      name: "夏普比率",
      value: formatNumber(sharpeRatio.value, 2),
      benchmark: "0.00", // 基准夏普比率
      difference: formatNumber(sharpeRatio.value, 2),
      type: "ratio"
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

const getReturnClass = (value: number) => {
  return value >= 0 ? "positive" : "negative";
};

const getSharpeClass = (value: number) => {
  if (value >= 1) return "excellent";
  if (value >= 0.5) return "good";
  return "poor";
};

// 净值图表配置
const getNavChartOptions = (): EChartsOption => {
  const isDarkMode = isDark.value;

  return {
    backgroundColor: isDarkMode ? "#1a1a1a" : "#ffffff",
    tooltip: {
      trigger: "axis",
      axisPointer: {
        type: "cross",
        lineStyle: {
          color: "#999",
          width: 1,
          type: "dashed"
        }
      },
      backgroundColor: "rgba(0,0,0,0.8)",
      borderColor: "transparent",
      textStyle: {
        color: "#fff"
      },
      formatter: (params: any) => {
        let html = `<div style="padding: 8px;">`;
        html += `<div style="margin-bottom: 4px; font-weight: bold;">${params[0].axisValue}</div>`;
        params.forEach((param: any) => {
          const color = param.color;
          const value = param.value.toFixed(4);
          const percentage = ((value - 1) * 100).toFixed(2);
          html += `<div style="display: flex; align-items: center; margin: 2px 0;">`;
          html += `<span style="display: inline-block; width: 10px; height: 10px; background: ${color}; margin-right: 8px; border-radius: 50%;"></span>`;
          html += `<span>${param.seriesName}: ${value} (${percentage}%)</span>`;
          html += `</div>`;
        });
        html += `</div>`;
        return html;
      }
    },
    legend: {
      data: ["策略净值", "基准净值", "最大回撤"],
      top: 5,
      left: "center",
      itemGap: 15,
      textStyle: {
        fontSize: 11,
        color: isDarkMode ? "#e5e5e5" : "#333"
      }
    },
    grid: {
      left: "30px",
      right: "15px", // 减少右边距，减少空白
      bottom: "20px", // 减少底部边距，减少空白
      top: "50px",
      containLabel: true
    },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: mockData.dates,
      axisLine: {
        lineStyle: {
          color: isDarkMode ? "#444" : "#ddd"
        }
      },
      axisTick: {
        show: false
      },
      axisLabel: {
        color: isDarkMode ? "#999" : "#666",
        fontSize: 11
      }
    },
    yAxis: [
      {
        type: "value",
        name: "净值",
        position: "left",
        nameGap: 30, // 小图Y轴标题距离
        scale: true,
        axisLine: {
          show: false
        },
        axisTick: {
          show: false
        },
        axisLabel: {
          color: "#ff6b6b",
          fontSize: 11,
          formatter: "{value}"
        },
        splitLine: {
          lineStyle: {
            color: isDarkMode ? "#333" : "#f0f0f0",
            type: "dashed"
          }
        }
      },
      {
        type: "value",
        name: "回撤(%)",
        position: "right",
        nameGap: 30, // 小图Y轴标题距离
        axisLine: {
          show: false
        },
        axisTick: {
          show: false
        },
        axisLabel: {
          color: "#ffa726",
          fontSize: 11,
          formatter: "{value}%"
        },
        splitLine: {
          show: false
        }
      }
    ],
    series: [
      {
        name: "策略净值",
        type: "line",
        yAxisIndex: 0,
        data: mockData.navData,
        smooth: true,
        symbol: "none",
        lineStyle: {
          color: "#ff6b6b",
          width: 2
        },
        areaStyle: {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: "rgba(255, 107, 107, 0.3)" },
              { offset: 1, color: "rgba(255, 107, 107, 0.05)" }
            ]
          }
        }
      },
      {
        name: "基准净值",
        type: "line",
        yAxisIndex: 0,
        data: mockData.benchmarkData,
        smooth: true,
        symbol: "none",
        lineStyle: {
          color: "#4ecdc4",
          width: 2
        }
      },
      {
        name: "最大回撤",
        type: "line",
        yAxisIndex: 1,
        data: mockData.drawdownData,
        smooth: true,
        symbol: "none",
        lineStyle: {
          color: "#ffa726",
          width: 2,
          type: "dashed"
        }
      }
    ]
  };
};

// 回撤图表配置
const getDrawdownChartOptions = (): EChartsOption => {
  const isDarkMode = isDark.value;

  return {
    backgroundColor: isDarkMode ? "#1a1a1a" : "#ffffff",
    tooltip: {
      trigger: "axis",
      axisPointer: {
        type: "cross",
        lineStyle: {
          color: "#999",
          width: 1,
          type: "dashed"
        }
      },
      backgroundColor: "rgba(0,0,0,0.8)",
      borderColor: "transparent",
      textStyle: {
        color: "#fff"
      },
      formatter: (params: any) => {
        const data = params[0];
        const drawdownPercent = (data.value * 100).toFixed(2);
        return `
          <div style="padding: 8px;">
            <div style="margin-bottom: 4px; font-weight: bold;">${data.axisValue}</div>
            <div style="display: flex; align-items: center;">
              <span style="display: inline-block; width: 10px; height: 10px; background: #ff6b6b; margin-right: 8px; border-radius: 50%;"></span>
              <span>回撤: ${drawdownPercent}%</span>
            </div>
          </div>
        `;
      }
    },
    legend: {
      data: ["回撤曲线"],
      top: 5,
      left: 15,
      textStyle: {
        fontSize: 11,
        color: isDarkMode ? "#e5e5e5" : "#333"
      }
    },
    grid: {
      left: "30px",
      right: "60px",
      bottom: "20px",
      top: "60px",
      containLabel: true
    },
    xAxis: {
      type: "category",
      data: mockData.dates,
      axisLine: {
        lineStyle: {
          color: isDarkMode ? "#444" : "#ddd"
        }
      },
      axisTick: {
        show: false
      },
      axisLabel: {
        color: isDarkMode ? "#999" : "#666",
        fontSize: 11
      }
    },
    yAxis: {
      type: "value",
      axisLine: {
        show: false
      },
      axisTick: {
        show: false
      },
      axisLabel: {
        color: isDarkMode ? "#999" : "#666",
        fontSize: 11,
        formatter: "{value}%"
      },
      splitLine: {
        lineStyle: {
          color: isDarkMode ? "#333" : "#f0f0f0",
          type: "dashed"
        }
      }
    },
    series: [
      {
        name: "回撤曲线",
        type: "line",
        data: mockData.drawdownData.map(d => (d * 100).toFixed(2)),
        smooth: true,
        symbol: "none",
        lineStyle: {
          color: "#ff6b6b",
          width: 2
        },
        areaStyle: {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: "rgba(255, 107, 107, 0.3)" },
              { offset: 1, color: "rgba(255, 107, 107, 0.05)" }
            ]
          }
        }
      }
    ]
  };
};

// 监听主题变化
watch(
  isDark,
  newIsDark => {
    console.log("主题变化:", newIsDark);
    nextTick(() => {
      setTimeout(() => {
        console.log("重新渲染合并图表");
        // 更新小图
        setNavOptions(getNavChartOptions());
        setTimeout(() => {
          resizeNav();
        }, 50);

        // 更新大图
        if (fullscreenVisible.value) {
          console.log("重新渲染全屏图表");
          updateFullscreenChart();
          setTimeout(() => {
            resizeFullscreen();
          }, 50);
        }
      }, 100);
    });
  },
  { immediate: false }
);

// 导出功能
const exportChart = () => {
  emit("export", "combined");
};

// 全屏图表功能
const openFullscreenChart = () => {
  fullscreenVisible.value = true;

  // 初始化日期范围
  if (!fullscreenDateRange.value) {
    const today = new Date();
    const oneYearAgo = new Date(
      today.getFullYear() - 1,
      today.getMonth(),
      today.getDate()
    );
    fullscreenDateRange.value = [oneYearAgo, today];
  }

  nextTick(() => {
    // 延迟初始化图表，确保DOM完全渲染
    setTimeout(() => {
      updateFullscreenChart();
      resizeFullscreen();

      // 设置ResizeObserver监听图表容器大小变化
      if (fullscreenChartRef.value) {
        const resizeObserver = new ResizeObserver(entries => {
          for (const entry of entries) {
            if (entry.contentRect.width > 0 && entry.contentRect.height > 0) {
              console.log("图表容器大小变化:", entry.contentRect);
              // 延迟调整图表大小，确保容器已完全渲染
              setTimeout(() => {
                resizeFullscreen();
              }, 50);
            }
          }
        });
        resizeObserver.observe(fullscreenChartRef.value);

        // 存储observer以便清理
        (fullscreenChartRef.value as any).__resizeObserver = resizeObserver;
      }
    }, 200);
  });
};

const closeFullscreenChart = () => {
  // 清理ResizeObserver
  if (
    fullscreenChartRef.value &&
    (fullscreenChartRef.value as any).__resizeObserver
  ) {
    (fullscreenChartRef.value as any).__resizeObserver.disconnect();
    delete (fullscreenChartRef.value as any).__resizeObserver;
  }

  fullscreenVisible.value = false;
};

const updateFullscreenChart = () => {
  setFullscreenOptions(getCombinedChartOptions());
  // 确保图表正确适应容器
  nextTick(() => {
    resizeFullscreen();
  });
};

const handleFullscreenDateChange = (dates: [Date, Date] | null) => {
  if (dates) {
    fullscreenDateRange.value = dates;
    // 这里可以根据日期范围重新生成数据
    updateFullscreenChart();
  }
};

const exportFullscreenChart = () => {
  // 导出全屏图表
  console.log("导出全屏图表");
};

// 样式类函数
const getValueClass = (value: string, type: string) => {
  const num = parseFloat(value.replace("%", ""));

  switch (type) {
    case "return":
      return num >= 0 ? "positive" : "negative";
    case "drawdown":
      return "negative";
    case "ratio":
      if (num >= 1) return "excellent";
      if (num >= 0.5) return "good";
      return "poor";
    default:
      return "neutral";
  }
};

const getDifferenceClass = (difference: string) => {
  const num = parseFloat(difference.replace("%", ""));
  return num > 0 ? "positive" : num < 0 ? "negative" : "neutral";
};

// 响应式处理
const handleResize = () => {
  resizeNav();
};

// 监听窗口大小变化
const handleWindowResize = () => {
  // 延迟执行，确保DOM更新完成
  setTimeout(() => {
    resizeNav();
  }, 100);
};

onMounted(() => {
  // 初始化合并图表
  setNavOptions(getNavChartOptions());

  window.addEventListener("resize", handleWindowResize);

  // 监听DOM类名变化来检测主题切换
  const observer = new MutationObserver(mutations => {
    mutations.forEach(mutation => {
      if (
        mutation.type === "attributes" &&
        mutation.attributeName === "class"
      ) {
        const target = mutation.target as HTMLElement;
        if (target === document.documentElement) {
          nextTick(() => {
            setTimeout(() => {
              setNavOptions(getNavChartOptions());
              setTimeout(() => resizeNav(), 50);
            }, 100);
          });
        }
      }
    });
  });

  // 开始观察document的class变化
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["class"]
  });

  // 延迟调整图表大小，确保容器已渲染
  setTimeout(() => {
    resizeNav();
  }, 200);
});

onUnmounted(() => {
  window.removeEventListener("resize", handleWindowResize);
});
</script>

<style scoped>
@media (width <= 768px) {
  .performance-header {
    flex-direction: column;
    gap: 8px;
    align-items: stretch;
  }

  .performance-controls {
    justify-content: center;
  }

  .chart-container-wrapper {
    padding: 4px;
  }
}

/* 响应式设计 */
@media (width <= 1200px) {
  .chart-controls {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }

  .control-group {
    justify-content: space-between;
    width: 100%;
  }

  .chart-info-panel {
    flex-direction: column;
    gap: 12px;
  }

  .info-item {
    justify-content: space-between;
  }
}

.strategy-performance {
  padding: 8px;
  margin-bottom: 8px;
  background: var(--el-bg-color);
  border-radius: 8px;
}

.performance-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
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

.performance-controls {
  display: flex;
  gap: 8px;
  align-items: center;
}

.performance-tabs {
  margin-top: 8px;
}

.chart-container-wrapper {
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
}

.chart-container {
  width: 100%;
  height: 100%;
  background: transparent;
  border-radius: 4px;
}

/* 标签页样式优化 - 与业绩统计保持一致 */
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

.fullscreen-chart-container {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  min-height: 0; /* 确保flex子元素可以收缩 */
  background: var(--el-bg-color);
}

.chart-controls {
  display: flex;
  flex-shrink: 0; /* 防止控制面板被压缩 */
  flex-wrap: wrap;
  gap: 20px;
  align-items: center;
  padding: 16px 20px;
  background: var(--el-bg-color-page);
  border-bottom: 1px solid var(--el-border-color);
}

.control-group {
  display: flex;
  gap: 8px;
  align-items: center;
}

.control-group label {
  font-size: 14px;
  color: var(--el-text-color-regular);
  white-space: nowrap;
}

.main-chart-area {
  position: relative; /* 确保图表容器正确定位 */
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  padding: 20px;
  overflow: hidden; /* 防止内容溢出 */
}

.fullscreen-chart {
  box-sizing: border-box; /* 确保边框包含在尺寸内 */
  flex: 1; /* 让图表容器自动填充可用空间 */
  width: 100%;
  height: 100%;
  min-height: 300px; /* 设置最小高度 */
  background: transparent;
  border: none; /* 移除边框 */
  border-radius: 8px;
}

.chart-info-panel {
  display: flex;
  flex-shrink: 0; /* 防止统计条被压缩 */
  flex-wrap: wrap;
  gap: 30px;
  align-items: center; /* 垂直居中 */
  justify-content: center; /* 统计信息居中显示 */
  min-height: 60px; /* 确保统计条有固定高度 */
  padding: 16px 20px;
  background: var(--el-bg-color-page);
  border-top: 1px solid var(--el-border-color);
}

.info-item {
  display: flex;
  gap: 8px;
  align-items: center;
}

.info-label {
  font-size: 14px;
  color: var(--el-text-color-regular);
}

.info-value {
  padding: 4px 8px;
  font-size: 16px;
  font-weight: 600;
  border-radius: 4px;
}

.nav-value {
  color: #ff6b6b;
  background: rgb(255 107 107 / 10%);
}

.drawdown-value {
  color: #4ecdc4;
  background: rgb(78 205 196 / 10%);
}

.return-value {
  color: #52c41a;
  background: rgb(82 196 26 / 10%);
}

.sharpe-value {
  color: #1890ff;
  background: rgb(24 144 255 / 10%);
}

/* 响应式设计 */
</style>
