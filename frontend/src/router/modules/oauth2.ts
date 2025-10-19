export default {
  path: "/oauth2",
  redirect: "/oauth2/callback",
  meta: {
    icon: "ri:information-line",
    showLink: false,
    title: "Oauth2 登录",
    rank: 9
  },
  children: [
    {
      path: "/oauth2/callback",
      name: "OAuth2Callback",
      component: () => import("@/views/oauth2/callback/index.vue"),
      meta: {
        title: "callback",
        showLink: false
      }
    }
  ]
} satisfies RouteConfigsTable;
