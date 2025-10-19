import { authorize } from "@/api/oauth";
import { message } from "@/utils/message";

export const to_oauth2_authorize = async () => {
  // 获取 OAuth 授权跳转地址
  authorize()
    .then(data => {
      if (data) {
        location.href = data.authorization_url;
      } else {
        message("获取 OAuth2 授权地址失败", { type: "error" });
      }
    })
    .catch(error => {
      if (error.response) {
        message(
          `获取 OAuth2 授权地址失败 ${
            error.response.data.detail.reason
              ? error.response.data.detail.reason
              : error.response.data.detail
          }`,
          {
            type: "error"
          }
        );
      } else {
        message(`获取 OAuth2 授权地址失败 ${error.message}`, {
          type: "error"
        });
      }
    });
};
