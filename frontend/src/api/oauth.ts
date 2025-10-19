import { http } from "@/utils/http";
import { baseUrlApi } from "./utils";

export type OAuth2AuthorizeResponse = {
  authorization_url: string;
};

// 用户登录响应
export type Oauth2LoginResponse = {
  /** token */
  access_token: string;
  /** 类型 */
  token_type: string;
};

export const authorize = () => {
  return http.request<OAuth2AuthorizeResponse>(
    "get",
    baseUrlApi("auth/xauth/authorize")
  );
};

export const callback = (code: string, state?: string) => {
  return http.request<Oauth2LoginResponse>(
    "get",
    baseUrlApi("auth/xauth/callback"),
    {
      params: { code, state }
    }
  );
};
