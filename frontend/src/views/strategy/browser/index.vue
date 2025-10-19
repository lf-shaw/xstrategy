<script setup lang="ts">
import { ref, computed, watch, onMounted, reactive } from "vue";
import {
  ElTable,
  ElButton,
  ElTableColumn,
  ElBreadcrumb,
  ElBreadcrumbItem,
  ElIcon,
  ElInput,
  ElPagination,
  ElMessageBox,
  ElMessage,
  FormInstance
} from "element-plus";
import {
  Folder,
  Document,
  Search,
  CopyDocument,
  Delete
} from "@element-plus/icons-vue";
import { useRenderIcon } from "@/components/ReIcon/src/hooks";

import EditPen from "@iconify-icons/ep/edit-pen";

import { toLocalTime } from "@/utils/date";

import { strategyAddRules, REGEXP_NAME } from "./rule";
import { useStrategy } from "./hook";
import { copyStrategy, createStrategy, deleteStrategy } from "@/api/strategy";
import { message } from "@/utils/message";
import { useDetail } from "../tags";

const { toDetail } = useDetail();

defineOptions({
  name: "StrategyBrowser"
});

const { nodes, modes, benchmarks, datasources, list_strategies } =
  useStrategy();

const breadcrumb = ref([]);
const currentData = ref(nodes);
const currentFolderName = ref("我的策略");
const searchQuery = ref("");
const currentPage = ref(1);
const pageSize = ref(10);

const currentPath = ref("");

const updateBreadcrumbPath = () => {
  currentPath.value = breadcrumb.value
    .map(item => item.name)
    .concat(currentFolderName.value)
    .join("/");
};

const enterFolder = folder => {
  if (folder.children) {
    breadcrumb.value.push({
      name: currentFolderName.value,
      data: currentData.value
    });
    currentData.value = folder.children;
    currentFolderName.value = folder.name;
    currentPage.value = 1; // 重置分页到第一页
    updateBreadcrumbPath();
  }
};

const navigateTo = index => {
  // 先记录当前位置
  const target = breadcrumb.value[index];
  // 截取面包屑导航到指定层级（不包括最后一级）
  breadcrumb.value = breadcrumb.value.slice(0, index);
  // 添加当前位置
  currentData.value = target.data;
  currentFolderName.value = target.name;
  // }
  currentPage.value = 1; // 重置分页到第一页
  updateBreadcrumbPath();
};

const createFolder = async () => {
  ElMessageBox.prompt("请输入文件夹名称", "新建文件夹", {
    confirmButtonText: "OK",
    cancelButtonText: "Cancel",
    inputPattern: REGEXP_NAME,
    inputErrorMessage:
      "合法的文件夹名只能包含字母、数字、中文和下划线且以中文或字母开头"
  })
    .then(async ({ value }) => {
      // 禁止重名
      if (currentData.value.some(item => item.name === value)) {
        ElMessage({
          type: "error",
          message: `不能创建重名文件夹`
        });
      } else {
        const newFolder = { name: value, children: [] };

        // 创建文件夹实际并不会与服务器通信

        // 成功
        currentData.value.push(newFolder);
        ElMessage({
          type: "success",
          message: `创建文件夹成功：${value}`
        });
      }
    })
    .catch(() => {});
};

// 创建新的策略文件
const formRef = ref();
const addStrategyFormRel = ref<FormInstance>();
const addStrategyVisible = ref(false);
const addStrategyForm = reactive({
  path: "",
  name: "",
  ds_tag: "",
  mode: "",
  description: "",
  benchmark: ""
});

function removePrefix(path: string): string {
  // 检查路径中是否包含 "/"
  // 注意根目录是 "我的策略"
  const index = path.indexOf("/");
  if (index !== -1) {
    // 移除第一个 "/" 及其前面的部分
    return path.substring(index + 1);
  } else {
    return ""; // 如果路径中不包含 "/", 返回空
  }
}
async function createNewStrategy(formEl: FormInstance | undefined) {
  if (!formEl) return;

  await formEl.validate(async (valid, _) => {
    if (!valid) {
      message("字段非法，请修正", { type: "error" });
      return;
    } else {
      if (currentData.value.some(item => item.name === addStrategyForm.name)) {
        message("策略已经存在，请更换", { type: "error" });
        return;
      }

      // 响应异步事件
      addStrategyForm.path = removePrefix(currentPath.value);
      await createStrategy(addStrategyForm)
        .then(res => {
          const newFile = {
            name: res.name,
            id: res.id,
            username: res.username,
            description: res.description,
            benchmark: res.benchmark,
            ds_tag: res.ds_tag,
            mode: res.mode,
            status: res.status,
            created_at: toLocalTime(res.created_at),
            last_run_at: toLocalTime(res.last_run_at)
          };

          // 隐藏对话框
          addStrategyVisible.value = false;

          // 重置表单
          addStrategyForm.path = "";
          addStrategyForm.name = "";
          addStrategyForm.ds_tag = "";
          addStrategyForm.mode = "";
          addStrategyForm.description = "";
          addStrategyForm.benchmark = "";

          // 成功
          currentData.value.push(newFile);
          message(`创建策略文件成功：${res.name}`, {
            type: "success"
          });
        })
        .catch(error => {
          message(
            `创建策略失败 ${
              error.response
                ? error.response.data.detail.reason
                  ? error.response.data.detail.reason
                  : error.response.data.detail
                : error.message
            }`,
            {
              type: "error"
            }
          );
        });
    }
  });
}

const copyItem = async item => {
  const defaultName = `${item.name}-copy`;
  ElMessageBox.prompt("请输入复制后的名称", "复制", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    inputValue: defaultName,
    inputValidator: value => {
      if (!value) return "名称不能为空";
      if (currentData.value.some(i => i.name === value)) return "名称已存在";
      return true;
    }
  })
    .then(async ({ value }) => {
      if (item.children) {
        ElMessage.error("不能复制文件夹");
      }
      const newItem = JSON.parse(JSON.stringify(item));
      newItem.name = value;

      await copyStrategy({ id: item.id, name: value })
        .then(res => {
          const newItem = {
            name: res.name,
            id: res.id,
            username: res.username,
            description: res.description,
            benchmark: res.benchmark,
            ds_tag: res.ds_tag,
            mode: res.mode,
            status: res.status,
            created_at: toLocalTime(res.created_at),
            last_run_at: toLocalTime(res.last_run_at)
          };

          // 成功
          currentData.value.push(newItem);
          ElMessage.success("复制成功");
        })
        .catch(error => {
          message(
            `创建策略失败 ${
              error.response
                ? error.response.data.detail.reason
                  ? error.response.data.detail.reason
                  : error.response.data.detail
                : error.message
            }`,
            {
              type: "error"
            }
          );
        });
    })
    .catch(() => {});
};

const deleteItem = async item => {
  ElMessageBox.confirm(`确定要删除 ${item.name} 吗？`, "删除", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning"
  })
    .then(async () => {
      const index = currentData.value.indexOf(item);
      if (index > -1) {
        // 先处理事件响应

        if (item.children) {
          message("不能删除文件夹", { type: "error" });
          return;
        } else {
          await deleteStrategy(item.id)
            .then(_ => {
              // 删除成功
              currentData.value.splice(index, 1);
              ElMessage.success("删除成功");
            })
            .catch(error => {
              message(
                `删除策略失败 ${
                  error.response
                    ? error.response.data.detail.reason
                      ? error.response.data.detail.reason
                      : error.response.data.detail
                    : error.message
                }`,
                {
                  type: "error"
                }
              );
            });
        }
      }
    })
    .catch(() => {});
};

const filteredData = computed(() => {
  let result = currentData.value;
  if (searchQuery.value) {
    result = result.filter(item => item.name.includes(searchQuery.value));
  }
  return result.sort((a, b) => a.name.localeCompare(b.name));
});

const paginatedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value;
  const end = start + pageSize.value;
  return filteredData.value.slice(start, end);
});

const handleSizeChange = newSize => {
  pageSize.value = newSize;
  currentPage.value = 1; // 重置分页到第一页
};

const handleCurrentChange = newPage => {
  currentPage.value = newPage;
};

const searchFiles = () => {
  // 触发重新计算 filteredData
  currentPage.value = 1; // 重置分页到第一页
};

const canGoBack = ref(false);
watch(currentData, () => {
  canGoBack.value = breadcrumb.value.length > 0;
});

async function handleStrategyDoubleClick(row) {
  // 文件夹双击忽略
  if (row.children) return;

  const id = parseInt(row.id);
  const name = row.name;
  const status = row.status;
  if (name) {
    toDetail({ name, id, status });
  }
}

onMounted(async () => {
  updateBreadcrumbPath();

  await list_strategies();
});
</script>

<template>
  <div>
    <div class="container">
      <div class="breadcrumb-container">
        <el-breadcrumb separator="/">
          <el-breadcrumb-item
            v-for="(item, index) in breadcrumb"
            :key="index"
            @click="navigateTo(index)"
          >
            <a>{{ item.name }}</a>
          </el-breadcrumb-item>
          <el-breadcrumb-item>{{ currentFolderName }}</el-breadcrumb-item>
        </el-breadcrumb>
        <div class="action-buttons">
          <el-button
            type="primary"
            :icon="Document"
            @click="addStrategyVisible = true"
            >创建策略</el-button
          >

          <el-button type="warning" :icon="Folder" plain @click="createFolder"
            >创建文件夹</el-button
          >

          <el-input
            v-model="searchQuery"
            placeholder="输入名称"
            clearable
            class="search-input"
          />
          <el-button
            type="info"
            plain
            style="margin-right: 0"
            @click="searchFiles"
            >搜索</el-button
          >
        </div>
      </div>
      <el-table
        :data="paginatedData"
        :default-sort="{ prop: 'name', order: 'descending' }"
        empty-text="点击 [创建策略] 新建您的策略"
        size="large"
        @row-dblclick="handleStrategyDoubleClick"
      >
        <!-- 名称列-->
        <el-table-column
          prop="name"
          label="名称"
          min-width="80px"
          sortable
          header-align="left"
          align="left"
        >
          <template #default="scope">
            <el-icon v-if="scope.row.children" class="icon-class">
              <folder style="color: darkorange" />
            </el-icon>
            <el-icon v-else class="icon-class">
              <document style="color: skyblue" />
            </el-icon>
            <span
              v-if="scope.row.children"
              class="folder-name"
              @click="enterFolder(scope.row)"
              >{{ scope.row.name }}</span
            >
            <span v-else>{{ scope.row.name }}</span>
          </template>
        </el-table-column>

        <!-- 创建时间列-->
        <el-table-column
          label="数据源"
          min-width="50px"
          header-align="center"
          align="center"
        >
          <template #default="scope">
            <span>{{ scope.row.ds_tag }}</span>
          </template>
        </el-table-column>

        <!-- 策略模式列-->
        <el-table-column
          label="模式"
          min-width="80px"
          header-align="center"
          align="center"
        >
          <template #default="scope">
            <span>{{ scope.row.mode }}</span>
          </template>
        </el-table-column>

        <!-- 策略模式列-->
        <el-table-column
          label="状态"
          min-width="50px"
          header-align="center"
          align="center"
        >
          <template #default="scope">
            <span>{{ scope.row.status }}</span>
          </template>
        </el-table-column>

        <!-- 策略模式列-->
        <el-table-column
          label="描述"
          min-width="100px"
          header-align="center"
          align="center"
          :show-overflow-tooltip="true"
          class-name="multi-line-tooltip"
        >
          <template #default="scope">
            <span>{{ scope.row.description }}</span>
          </template>
        </el-table-column>

        <!-- 创建时间列-->
        <el-table-column
          label="创建时间"
          min-width="80px"
          sortable
          header-align="center"
          align="center"
        >
          <template #default="scope">
            <span>{{ scope.row.created_at }}</span>
          </template>
        </el-table-column>

        <!-- 创建时间列-->
        <el-table-column
          label="最后运行"
          min-width="80px"
          header-align="center"
          align="center"
        >
          <template #default="scope">
            <span>{{ scope.row.last_run_at }}</span>
          </template>
        </el-table-column>

        <!-- 操作列-->
        <el-table-column
          label="操作"
          width="140px"
          header-align="center"
          align="center"
        >
          <template #default="scope">
            <el-button
              v-if="!scope.row.children"
              type="warning"
              plain
              size="small"
              @click="copyItem(scope.row)"
              >复制</el-button
            >
            <el-button
              v-if="!scope.row.children"
              type="danger"
              plain
              size="small"
              @click="deleteItem(scope.row)"
              >删除</el-button
            >
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-container">
        <el-pagination
          :current-page="currentPage"
          :page-sizes="[10, 20, 30]"
          :page-size="pageSize"
          layout="total, sizes, prev, pager, next, jumper"
          :total="filteredData.length"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </div>

    <!-- 添加策略对话框 -->

    <el-dialog
      v-model="addStrategyVisible"
      title="添加策略"
      width="30%"
      align-center
    >
      <!--主体部分 -->
      <el-form
        ref="addStrategyFormRel"
        :model="addStrategyForm"
        status-icon
        :rules="strategyAddRules"
        label-width="110px"
        class="demo-ruleForm"
        label-position="left"
      >
        <el-form-item label="请输入策略名*" prop="name">
          <el-input
            v-model="addStrategyForm.name"
            clearable
            placeholder="策略名"
            autocomplete="off"
            :prefix-icon="useRenderIcon(EditPen)"
          />
        </el-form-item>

        <el-form-item label="请选择模式" prop="mode">
          <el-select
            v-model="addStrategyForm.mode"
            style="width: 100%"
            filterable
            clearable
            placeholder="请选择"
          >
            <el-option
              v-for="item in modes"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            >
              <span style="float: left">{{ item.value }}</span>
              <span
                style="
                  float: right;
                  font-size: 13px;
                  color: var(--el-text-color-secondary);
                "
                >{{ item.description }}</span
              >
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="请选择数据源*" prop="ds_tag">
          <el-select
            v-model="addStrategyForm.ds_tag"
            style="width: 100%"
            filterable
            clearable
            placeholder="请选择"
          >
            <el-option
              v-for="item in datasources"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            >
              <span style="float: left">{{ item.value }}</span>
              <span
                style="
                  float: right;
                  font-size: 13px;
                  color: var(--el-text-color-secondary);
                "
                >{{ item.description }}</span
              >
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="请选择基准" prop="benchmark">
          <el-select
            v-model="addStrategyForm.benchmark"
            style="width: 100%"
            filterable
            clearable
            placeholder="请选择"
          >
            <el-option
              v-for="item in benchmarks"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            >
              <span style="float: left">{{ item.value }}</span>
              <span
                style="
                  float: right;
                  font-size: 13px;
                  color: var(--el-text-color-secondary);
                "
                >{{ item.description }}</span
              >
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="请输入描述" prop="description">
          <el-input
            v-model="addStrategyForm.description"
            clearable
            placeholder="描述"
            autocomplete="off"
            :prefix-icon="useRenderIcon(EditPen)"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <span class="dialog-footer">
          <el-button @click="addStrategyVisible = false">取 消</el-button>
          <el-button
            type="primary"
            @click="createNewStrategy(addStrategyFormRel)"
            >确 定</el-button
          >
        </span></template
      >
    </el-dialog>
  </div>
</template>

<style scoped>
.container {
  width: 80%;
  margin: 0 auto;
  margin-top: 30px;
}

.breadcrumb-container {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.action-buttons {
  display: flex;
  align-items: center;
  margin-left: auto;
}

.action-buttons .el-button {
  margin-right: 8px;
}

.icon-class {
  margin-right: 8px;
}

.folder-name {
  color: inherit;
  text-decoration: none;
  cursor: pointer;
}

.search-input {
  width: 150px;
  margin-right: 8px;
  margin-left: 20px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
