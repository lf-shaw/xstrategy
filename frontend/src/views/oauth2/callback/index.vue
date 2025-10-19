<script setup lang="ts">
import { callback } from "@/api/oauth";
import { addPathMatch } from "@/router/utils";
import { usePermissionStoreHook } from "@/store/modules/permission";
import { message } from "@/utils/message";
import { onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useUserStoreHook } from "@/store/modules/user";
import { error } from "console";

defineOptions({
  // name 作为一种规范最好必须写上并且和路由的name保持一致
  name: "OAuth2Callback"
});

const route = useRoute();
const router = useRouter();

function processLoginRoute() {
  // 全部采取静态路由模式
  usePermissionStoreHook().handleWholeMenus([]);
  addPathMatch();

  // 登录成功，跳转
  const redirect = route?.query?.redirect;
  if (redirect) {
    if (Array.isArray(redirect) && redirect.length > 0) {
      router.push(redirect[0]);
    } else {
      router.push(redirect as string);
    }
  } else {
    router.push("/");
  }
}

const onAuth = async route => {
  const query = route.query;
  if (!query || !query.code || !query.state) {
    message("OAuth2 授权码申请失败", { type: "error" });
    return;
  } else {
    await useUserStoreHook()
      .login(query.code, query.state)
      .then(_ => {
        useUserStoreHook()
          .getUser()
          .then(user => {
            if (user) {
              processLoginRoute();
              message(`用户 ${user.username} 登录成功，欢迎回来!`, {
                type: "success"
              });
            } else {
              message("登录失败，请检查用户名或密码是否正确", {
                type: "error"
              });
            }
          })
          .catch(error => {
            if (error.response) {
              message(
                `登录失败 ${
                  error.response.data.detail.reason
                    ? error.response.data.detail.reason
                    : error.response.data.detail
                }`,
                {
                  type: "error"
                }
              );
            } else {
              message(`登录失败 ${error.message}`, { type: "error" });
            }
          });
      })
      .catch(error => {
        if (error.response) {
          message(
            `登录失败 ${
              error.response.data.detail.reason
                ? error.response.data.detail.reason
                : error.response.data.detail
            }`,
            {
              type: "error"
            }
          );
        } else {
          message(`登录失败 ${error.message}`, { type: "error" });
        }
      });
  }
};

onMounted(async () => {
  await router.isReady();
  onAuth(route);
});
</script>

<template>
  <div />
</template>
