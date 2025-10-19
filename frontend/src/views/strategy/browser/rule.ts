import { reactive } from "vue";
import type { FormRules } from "element-plus";

/** 数字、字母和下划线的组合，且必须由字母开头 */
export const REGEXP_NAME = /^[a-zA-Z\u4e00-\u9fa5][\w\u4e00-\u9fa5]*$/;

/** 添加用户校验 */
const strategyAddRules = reactive(<FormRules>{
  name: [
    {
      validator: (rule, value, callback) => {
        if (value === "") {
          callback(new Error("请输入策略名"));
        } else if (!REGEXP_NAME.test(value)) {
          callback(
            new Error("策略名应为数字、字母和下划线组合且必须由字母开头")
          );
        } else if (value.length > 32 || value.length < 3) {
          callback(new Error("用户名长度应该在 3-32 之间"));
        } else {
          callback();
        }
      },
      trigger: "blur"
    }
  ],
  mode: [
    {
      validator: (rule, value, callback) => {
        if (value === "") {
          callback(new Error("请选择策略模式"));
        } else {
          callback();
        }
      },
      trigger: "blur"
    }
  ],
  ds_tag: [
    {
      validator: (rule, value, callback) => {
        if (value === "") {
          callback(new Error("请选择数据源"));
        } else {
          callback();
        }
      },
      trigger: "blur"
    }
  ]
});

export { strategyAddRules };
