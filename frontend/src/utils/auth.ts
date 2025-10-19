import Cookies from "js-cookie";
import { useUserStoreHook } from "@/store/modules/user";
import { storageLocal, isString, isIncludeAllChildren } from "@pureadmin/utils";

export type UserInfo = {
  /** 用户名 */
  username: string;
  /** 用户组 */
  group: string;
  /** 当前登录用户的角色 */
  roles: Array<string>;
};

export type AccessToken = {
  /** token */
  access_token: string;
  /** 类型 */
  token_type: string;
};

export const userKey = "user-info";
export const TokenKey = "authorized-token";

/**
 * 通过`multiple-tabs`是否在`cookie`中，判断用户是否已经登录系统，
 * 从而支持多标签页打开已经登录的系统后无需再登录。
 * 浏览器完全关闭后`multiple-tabs`将自动从`cookie`中销毁，
 * 再次打开浏览器需要重新登录系统
 * */
export const multipleTabsKey = "multiple-tabs";

/**
 * @description 根据登录响应保存 token 到 Cookies
 */
export function setToken(data: AccessToken) {
  Cookies.set(TokenKey, JSON.stringify(data));
}

/**
 * @description 获取 Cookies 保存的 token 信息
 */
export function getToken(): AccessToken {
  const token = Cookies.get(TokenKey);
  if (token) return JSON.parse(token);
}

// 保存用户信息
export function setUserInfo(info: UserInfo) {
  useUserStoreHook().SET_USERNAME(info.username);
  useUserStoreHook().SET_group(info.group);
  useUserStoreHook().SET_ROLES(info.roles);

  storageLocal().setItem(userKey, {
    username: info.username,
    group: info.group,
    roles: info.roles
  });
}

/**
 * @description 获取 Cookies 保存的 用户名 信息
 */
export function getUsername(): string {
  return Cookies.get("username");
}

/** 删除`token`以及key值为`user-info`的localStorage信息 */
export function removeToken() {
  Cookies.remove(TokenKey);
  Cookies.remove(multipleTabsKey);
  storageLocal().removeItem(userKey);
}

/** 格式化token（jwt格式） */
export const formatToken = (token: string): string => {
  return "Bearer " + token;
};

/** 是否有按钮级别的权限（根据登录接口返回的`permissions`字段进行判断）*/
export const hasPerms = (value: string | Array<string>): boolean => {
  if (!value) return false;
  const allPerms = "*:*:*";
  const { permissions } = useUserStoreHook();
  if (!permissions) return false;
  if (permissions.length === 1 && permissions[0] === allPerms) return true;
  const isAuths = isString(value)
    ? permissions.includes(value)
    : isIncludeAllChildren(value, permissions);
  return isAuths ? true : false;
};
