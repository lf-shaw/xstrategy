import { defineStore } from "pinia";
import Cookies from "js-cookie";
import {
  type userType,
  store,
  router,
  resetRouter,
  routerArrays,
  storageLocal
} from "../utils";
import { type UserSchema, getUser } from "@/api/user";
import { useMultiTagsStoreHook } from "./multiTags";
import {
  type UserInfo,
  setToken,
  removeToken,
  userKey,
  setUserInfo
} from "@/utils/auth";
import { callback, type Oauth2LoginResponse } from "@/api/oauth";

export const useUserStore = defineStore({
  id: "xauth-user",
  state: (): userType => ({
    // 用户名
    username: storageLocal().getItem<UserInfo>(userKey)?.username ?? "",
    // 用户组
    group: storageLocal().getItem<UserInfo>(userKey)?.group ?? "",
    // 页面级别权限
    roles: storageLocal().getItem<UserInfo>(userKey)?.roles ?? []
  }),
  actions: {
    /** 存储用户名 */
    SET_USERNAME(username: string) {
      this.username = username;
      Cookies.set("username", username);
    },
    /** 存储用户组 */
    SET_group(group: string) {
      this.group = group;
    },
    /** 存储角色 */
    SET_ROLES(roles: Array<string>) {
      this.roles = roles;
    },

    /** 登入 */
    async login(code: string, state?: string) {
      return new Promise<Oauth2LoginResponse>((resolve, reject) => {
        callback(code, state)
          .then(resp => {
            if (resp) {
              setToken(resp);
            }
            resolve(resp);
          })
          .catch(error => {
            reject(error);
          });
      });
    },

    /** 获取用户信息 */
    async getUser() {
      return new Promise<UserSchema>((resolve, reject) => {
        getUser()
          .then(resp => {
            if (resp) {
              const { username, roles, group } = resp;

              // 保存必要的用户信息到 session
              setUserInfo({ username, roles, group });

              // 传递结果
              resolve(resp);
            }
          })
          .catch(error => {
            reject(error);
          });
      });
    },

    /** 前端登出（不调用接口） */
    logOut() {
      this.username = "";
      this.roles = [];
      this.group = [];
      removeToken();
      useMultiTagsStoreHook().handleTags("equal", [...routerArrays]);
      resetRouter();
      router.push("/login");
    }
  }
});

export function useUserStoreHook() {
  return useUserStore(store);
}
