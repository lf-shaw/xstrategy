import { http } from "@/utils/http";
import { baseUrlApi } from "./utils";

// 后端返回的用户信息
export type UserSchema = {
  /** 用户名 */
  username: string;
  /** 真实姓名 */
  realname: string;
  /** 邮箱 */
  email: string;
  /** 用户组 */
  group?: string;
  /** 当前登录用户的角色 */
  roles?: Array<string>;
  /** 是否激活状态 */
  is_active: boolean;
  /** 是否超级用户 */
  is_superuser: boolean;
};

export type RoleSchema = {
  name: string;
  description: string;
};

export type GroupSchema = {
  name: string;
  description: string;
};

/** 获取用户信息 */
export const getUser = () => {
  return http.request<UserSchema>("get", baseUrlApi("users/me"));
};

/** 更新自己 */
export const updateMyself = (data?: object) => {
  return http.request<UserSchema>("patch", baseUrlApi("user/me"), {
    data: data
  });
};

/** 获取所有用户 */
export const getUserList = () => {
  return http.request<Array<UserSchema>>("get", baseUrlApi("user/list"));
};

/** 查询用户 */
export const queryUser = (username: string) => {
  return http.request<Array<UserSchema>>("get", baseUrlApi("user/query/"), {
    params: { username }
  });
};

/** 创建用户 */
export const createUser = (data?: object) => {
  return http.request<UserSchema>("post", baseUrlApi("user/create"), {
    data: data
  });
};

/** 删除用户 */
export const deleteUser = (username: string) => {
  return http.request<object>("delete", baseUrlApi(`user/${username}`));
};

/** 更新用户 */
export const updateUser = (username: string, data?: object) => {
  return http.request<UserSchema>("patch", baseUrlApi(`user/${username}`), {
    data: data
  });
};

/** 重置密码 */
export const resetPassword = (username: string) => {
  return http.request<object>(
    "post",
    baseUrlApi(`user/reset_password/${username}`)
  );
};

/** 添加 role */
export const createRole = (data: object) => {
  return http.request<RoleSchema>("post", baseUrlApi("user/role/create"), {
    data: data
  });
};

/** 查询 role */
export const queryRole = (name: string) => {
  return http.request<Array<RoleSchema>>(
    "get",
    baseUrlApi("user/role/query/"),
    {
      params: { name }
    }
  );
};

/** 删除 role */
export const deleteRole = (name: string) => {
  return http.request<object>("delete", baseUrlApi(`user/role/${name}`));
};

/** 列出所有 role */
export const getRoleList = () => {
  return http.request<Array<RoleSchema>>("get", baseUrlApi("user/role/list"));
};

/** 更新 group */
export const updateRole = (name: string, data: object) => {
  return http.request<RoleSchema>("patch", baseUrlApi(`user/role/${name}`), {
    data: data
  });
};

/** 添加 group */
export const createGroup = (data: object) => {
  return http.request<GroupSchema>("post", baseUrlApi("user/group/create"), {
    data: data
  });
};

/** 查询 group */
export const queryGroup = (name: string) => {
  return http.request<Array<GroupSchema>>(
    "get",
    baseUrlApi("user/group/query/"),
    {
      params: { name }
    }
  );
};

/** 列出所有 group */
export const getGroupList = () => {
  return http.request<Array<GroupSchema>>("get", baseUrlApi("user/group/list"));
};

/** 更新 group */
export const updateGroup = (name: string, data: object) => {
  return http.request<GroupSchema>("patch", baseUrlApi(`user/group/${name}`), {
    data: data
  });
};

/** 删除 group */
export const deleteGroup = (name: string) => {
  return http.request<object>("delete", baseUrlApi(`user/group/${name}`));
};
