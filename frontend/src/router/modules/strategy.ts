export default {
  path: "/strategy",
  meta: {
    icon: "baselineFitbit",
    title: "策略研究"
  },

  children: [
    {
      path: "/strategy/editor",
      component: () => import("@/views/strategy/editor/index.vue"),
      name: "StrategyEditor",
      meta: {
        icon: "baselineKey",
        title: "策略编辑",
        showParent: true,
        keepAlive: true,
        showLink: false
      }
    },
    {
      path: "/strategy/browser",
      component: () => import("@/views/strategy/browser/index.vue"),
      name: "StrategyBrowser",
      meta: {
        icon: "baselineKey",
        title: "策略列表",
        showParent: true,
        keepAlive: true,
        showLink: true
      }
    }
  ]
};
