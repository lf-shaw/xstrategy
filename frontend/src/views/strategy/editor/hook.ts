import type { DailyPnL } from "@/api/strategy";

import { type EchartOptions, useDark, useECharts } from "@pureadmin/utils";
import { computed, reactive, type Ref, ref } from "vue";

export const useStrategy = () => {
  // 加载状态
  const loading = ref(false);

  // 策略信息
  const strategy = reactive({
    id: -1,
    username: "",
    name: "",
    description: "",
    benchmark: "",
    ds_tag: "",
    mode: "",
    status: "",
    content: "",
    created_at: "",
    last_run_at: ""
  });

  // 交易参数
  const trading_params = reactive({
    is_t0: false,
    shortable: false,
    instant_fill: false,
    record_daily_position: false,
    fill_type: "AVG",
    stop_limit: 0,
    slippage: 0
  });

  // 保证金参数
  const margin_params = reactive({
    type: "STOCK",
    risk_free_rate: 0,
    margin_cash_cost: 0,
    margin_security_cost: 0,
    margin_cash_ratio: 0,
    margin_ratio_long: 0,
    margin_ratio_short: 0,
    annualization_factor: 0
  });

  // 成本参数
  const cost_params = reactive({
    type: "STOCK",
    commission_rate: 0,
    min_commission: 0,
    tax_rate: 0
  });

  const pnls = reactive([
    {
      dt: "",
      cash: 0,
      cost: 0,
      net_value: 0,
      market_value: 0,
      turnover: 0
    }
  ]);

  const holdings = reactive([
    {
      sid: "",
      net_value: 0,
      weight: 0
    }
  ]);

  //#region 策略数据

  const { isDark } = useDark();
  const theme: EchartOptions["theme"] = computed(() => {
    return isDark.value ? "dark" : "default";
  });

  const navChartRef = ref<HTMLDivElement | null>(null);
  const { setOptions, resize } = useECharts(
    navChartRef as Ref<HTMLDivElement>,
    {
      theme
    }
  );

  function resizeChart() {
    resize();
  }

  function plot_strategy_nav(pnls: DailyPnL[]) {
    if (pnls.length === 0) return;

    const dts = pnls.map((item: DailyPnL) => item.dt);
    const nav0 = pnls[0].net_value;
    const nav = pnls.map((item: DailyPnL) => item.net_value / nav0);

    // 策略图
    setOptions({
      xAxis: {
        type: "category",
        boundaryGap: false,
        data: dts,
        axisLabel: {
          fontSize: "10"
        }
      },
      grid: {
        top: "5%",
        left: "10%",
        right: "5%",
        bottom: "10%"
      },
      yAxis: {
        type: "value",
        boundaryGap: [0, "100%"],
        min: value => {
          return value.min - 0.1;
        },
        max: value => {
          return value.max + 0.1;
        },
        axisLabel: {
          fontSize: "10",
          formatter(value) {
            return value.toFixed(2);
          }
        }
      },
      series: [
        {
          // 根据名字对应到相应的系列
          name: "nav",
          type: "line",
          sampling: "lttb",
          data: nav
        }
      ],
      animation: false,
      noDataLoading: true
    });
  }

  //#endregion

  return {
    loading,
    strategy,
    trading_params,
    margin_params,
    cost_params,
    pnls,
    holdings,
    resizeChart,
    plot_strategy_nav,
    navChartRef
  };
};
