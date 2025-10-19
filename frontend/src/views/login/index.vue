<script setup lang="ts">
import Motion from "./utils/motion";
import { useNav } from "@/layout/hooks/useNav";

import { useLayout } from "@/layout/hooks/useLayout";
import { avatar } from "./utils/static";
import { ref, onMounted, onBeforeUnmount } from "vue";
import { useDataThemeChange } from "@/layout/hooks/useDataThemeChange";

import dayIcon from "@/assets/svg/day.svg?component";
import darkIcon from "@/assets/svg/dark.svg?component";

import { to_oauth2_authorize } from "./hook";

defineOptions({
  name: "Login"
});

const loading = ref(false);

const { initStorage } = useLayout();
initStorage();

const { dataTheme, overallStyle, dataThemeChange } = useDataThemeChange();
dataThemeChange(overallStyle.value);
const { title } = useNav();

const onLogin = async () => {
  loading.value = true;

  await to_oauth2_authorize();
};

/** 使用公共函数，避免`removeEventListener`失效 */
function onkeypress({ code }: KeyboardEvent) {
  if (["Enter", "NumpadEnter"].includes(code)) {
    onLogin();
  }
}

onMounted(() => {
  window.document.addEventListener("keypress", onkeypress);
});

onBeforeUnmount(() => {
  window.document.removeEventListener("keypress", onkeypress);
});
</script>

<template>
  <div class="select-none">
    <div class="flex-c absolute right-5 top-3">
      <!-- 主题 -->
      <el-switch
        v-model="dataTheme"
        inline-prompt
        :active-icon="dayIcon"
        :inactive-icon="darkIcon"
        @change="dataThemeChange"
      />
    </div>
    <div class="login-container">
      <div class="login-box">
        <div class="login-form">
          <div style="text-align: center">
            <avatar style="display: inline-block; vertical-align: middle" />
            <div style="display: inline-block; vertical-align: middle" />
          </div>
          <div style="margin-top: 10px; font-size: 24pt">
            登录到 {{ title }}
          </div>

          <el-form size="large">
            <Motion :delay="250">
              <el-button
                class="w-full mt-4"
                size="large"
                type="primary"
                :loading="loading"
                @click="onLogin()"
              >
                使用 XAuth Connect 继续
              </el-button>
            </Motion>
          </el-form>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
@import url("@/style/login.css");
</style>

<style lang="scss" scoped>
:deep(.el-input-group__append, .el-input-group__prepend) {
  padding: 0;
}
</style>
