// import "@/utils/sso";
import { getConfig } from "@/config";
import NProgress from "@/utils/progress";
import { buildHierarchyTree } from "@/utils/tree";
import remainingRouter from "./modules/remaining";
import { useMultiTagsStoreHook } from "@/store/modules/multiTags";
import { usePermissionStoreHook } from "@/store/modules/permission";
import {
  isUrl,
  openLink,
  storageLocal,
  storageSession
} from "@pureadmin/utils";
import {
  ascending,
  getHistoryMode,
  findRouteByPath,
  handleAliveRoute,
  formatTwoStageRoutes,
  formatFlatteningRoutes,
  addPathMatch,
  hasRoutePemission
} from "./utils";
import {
  type Router,
  createRouter,
  type RouteRecordRaw,
  type RouteComponent
} from "vue-router";
import { type UserInfo, userKey, getToken, getUsername } from "@/utils/auth";
import { useUserStoreHook } from "@/store/modules/user";
import { message } from "@/utils/message";
import { to_oauth2_authorize } from "@/views/login/hook";

/** 自动导入全部静态路由，无需再手动引入！匹配 src/router/modules 目录（任何嵌套级别）中具有 .ts 扩展名的所有文件，除了 remaining.ts 文件
 * 如何匹配所有文件请看：https://github.com/mrmlnc/fast-glob#basic-syntax
 * 如何排除文件请看：https://cn.vitejs.dev/guide/features.html#negative-patterns
 */
const modules: Record<string, any> = import.meta.glob(
  ["./modules/**/*.ts", "!./modules/**/remaining.ts"],
  {
    eager: true
  }
);

/** 原始静态路由（未做任何处理） */
const routes = [];

Object.keys(modules).forEach(key => {
  routes.push(modules[key].default);
});

/** 导出处理后的静态路由（三级及以上的路由全部拍成二级） */
export const constantRoutes: Array<RouteRecordRaw> = formatTwoStageRoutes(
  formatFlatteningRoutes(buildHierarchyTree(ascending(routes.flat(Infinity))))
);

/** 用于渲染菜单，保持原始层级 */
export const constantMenus: Array<RouteComponent> = ascending(
  routes.flat(Infinity)
).concat(...remainingRouter);

/** 不参与菜单的路由 */
export const remainingPaths = Object.keys(remainingRouter).map(v => {
  return remainingRouter[v].path;
});

/** 创建路由实例 */
export const router: Router = createRouter({
  history: getHistoryMode(import.meta.env.VITE_ROUTER_HISTORY),
  routes: constantRoutes.concat(...(remainingRouter as any)),
  strict: true,
  scrollBehavior(to, from, savedPosition) {
    return new Promise(resolve => {
      if (savedPosition) {
        return savedPosition;
      } else {
        if (from.meta.saveSrollTop) {
          const top: number =
            document.documentElement.scrollTop || document.body.scrollTop;
          resolve({ left: 0, top });
        }
      }
    });
  }
});

/** 重置路由 */
export function resetRouter() {
  router.getRoutes().forEach(route => {
    const { name, meta } = route;
    if (name && router.hasRoute(name) && meta?.backstage) {
      router.removeRoute(name);
      router.options.routes = formatTwoStageRoutes(
        formatFlatteningRoutes(
          buildHierarchyTree(ascending(routes.flat(Infinity)))
        )
      );
    }
  });
  usePermissionStoreHook().clearAllCachePage();
}

/** 路由白名单 */
const whiteList = ["/login", "/auto_login", "/oauth2/callback"];

/** 初始化以及刷新后调用生成路由 */
router.beforeEach((to: ToRouteType, _from, next) => {
  // 如果要缓存目的地页面
  if (to.meta?.keepAlive) {
    handleAliveRoute(to, "add");
    // 页面整体刷新和点击标签页刷新
    if (_from.name === undefined || _from.name === "Redirect") {
      handleAliveRoute(to);
    }
  }

  NProgress.start();

  // 外部链接
  const externalLink = isUrl(to?.name as string);
  if (!externalLink) {
    to.matched.some(item => {
      if (!item.meta.title) return "";
      const Title = getConfig().Title;
      if (Title) document.title = `${item.meta.title} | ${Title}`;
      else document.title = item.meta.title as string;
    });
  }

  /** 如果已经登录并存在登录信息后不能跳转到路由白名单，而是继续保持在当前页面 */
  function toCorrectRoute() {
    whiteList.includes(to.fullPath) ? next(_from.fullPath) : next();
  }

  // 是否有 token：存在 cookies
  const token = getToken();

  // 如果没有 token，转向登录
  if (!token) {
    if (to.path !== "/login") {
      // 白名单的直接跳转
      if (whiteList.indexOf(to.path) !== -1) {
        next();
      } else {
        next({ path: "/login", query: { redirect: to.fullPath } });
      }
    } else {
      // 触发自动登录
      if (to.query?.auto && to.query?.auto == "1") {
        to_oauth2_authorize();
      }
      next();
    }
  } else {
    const userInfo = storageLocal().getItem<UserInfo>(userKey);

    // 如果有用户信息且用户名与 Cookies 中保存的一致，直接使用
    if (userInfo && userInfo.username == getUsername()) {
      // 无权限跳转403页面
      if (!hasRoutePemission(to, userInfo.roles, userInfo.group)) {
        next({ path: "/error/403" });
      }
      if (_from?.name) {
        // name为超链接
        if (externalLink) {
          openLink(to?.name as string);
          NProgress.done();
        } else {
          toCorrectRoute();
        }
      } else {
        // 刷新
        if (
          usePermissionStoreHook().wholeMenus.length === 0 &&
          to.path !== "/login"
        ) {
          usePermissionStoreHook().handleWholeMenus([]);
          addPathMatch();
          if (!useMultiTagsStoreHook().getMultiTagsCache) {
            const { path } = to;
            const route = findRouteByPath(
              path,
              router.options.routes[0].children
            );
            // query、params模式路由传参数的标签页不在此处处理
            if (route && route.meta?.title) {
              useMultiTagsStoreHook().handleTags("push", {
                path: route.path,
                name: route.name,
                meta: route.meta
              });
            }
          }
        }
        toCorrectRoute();
      }
    } // 重新拉取用户信息
    else {
      useUserStoreHook()
        .getUser()
        .then(_ => {
          const userInfo = storageSession().getItem<UserInfo>(userKey);
          // 不是 admin；无权限（角色不对，或者，组别不对）跳转403页面
          if (!hasRoutePemission(to, userInfo.roles, userInfo.group)) {
            next({ path: "/error/403" });
          }
          if (_from?.name) {
            // name为超链接
            if (externalLink) {
              openLink(to?.name as string);
              NProgress.done();
            } else {
              toCorrectRoute();
            }
          } else {
            // 刷新
            if (
              usePermissionStoreHook().wholeMenus.length === 0 &&
              to.path !== "/login"
            ) {
              usePermissionStoreHook().handleWholeMenus([]);
              addPathMatch();
              if (!useMultiTagsStoreHook().getMultiTagsCache) {
                const { path } = to;
                const route = findRouteByPath(
                  path,
                  router.options.routes[0].children
                );
                // query、params模式路由传参数的标签页不在此处处理
                if (route && route.meta?.title) {
                  useMultiTagsStoreHook().handleTags("push", {
                    path: route.path,
                    name: route.name,
                    meta: route.meta
                  });
                }
              }
            }
            toCorrectRoute();
          }
        })
        .catch(error => {
          message(`获取用户信息失败 ${error.message}`, { type: "error" });
          if (to.path !== "/login") {
            if (whiteList.indexOf(to.path) !== -1) {
              next();
            } else {
              next({ path: "/login", query: { redirect: to.fullPath } });
            }
          } else {
            next();
          }
        });
    }
  }
});

router.afterEach(() => {
  NProgress.done();
});

export default router;
