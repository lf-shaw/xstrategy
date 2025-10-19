import type { PaginationProps } from "@pureadmin/table";
import { reactive, ref, computed, onMounted } from "vue";
import { toLocalTime } from "@/utils/date";

export function useTask() {
  const form = reactive({
    name: ""
  });
  const dataList = ref([]);
  // 不默认加载
  const loading = ref(false);
  const pagination = reactive<PaginationProps>({
    total: 0,
    pageSize: 10,
    currentPage: 1,
    background: true
  });

  const columns: TableColumnList = [
    {
      label: "id",
      prop: "strategy_id",
      hide: true
    },
    {
      label: "名称",
      prop: "name",
      minWidth: 100
    },
    {
      label: "路径",
      prop: "path",
      minWidth: 100
    },
    {
      label: "状态",
      prop: "status",
      minWidth: 50
    },
    {
      label: "进度",
      prop: "status",
      minWidth: 50
    },
    {
      label: "启动时间",
      minWidth: 90,
      prop: "started_at",
      formatter: ({ started_at }) => toLocalTime(started_at)
    },
    {
      label: "结束时间",
      minWidth: 90,
      prop: "finished_at",
      formatter: ({ finished_at }) => toLocalTime(finished_at)
    },
    {
      label: "消息",
      prop: "message",
      minWidth: 100,
      showOverflowTooltip: true
    }
  ];
  const buttonClass = computed(() => {
    return [
      "!h-[20px]",
      "reset-margin",
      "!text-gray-500",
      "dark:!text-white",
      "dark:hover:!text-primary"
    ];
  });

  function handleSizeChange(val: number) {
    console.log(`${val} items per page`);
  }

  function handleCurrentChange(val: number) {
    console.log(`current page: ${val}`);
  }

  function handleSelectionChange(val) {
    console.log("handleSelectionChange", val);
  }

  async function onSearch() {
    loading.value = true;

    if (form.name) {
    }

    setTimeout(() => {
      loading.value = false;
    }, 500);
  }

  const resetForm = formEl => {
    if (!formEl) return;
    formEl.resetFields();
    onSearch();
  };

  onMounted(() => {
    onSearch();
  });

  return {
    form,
    loading,
    columns,
    dataList,
    pagination,
    buttonClass,
    onSearch,
    resetForm,
    handleSizeChange,
    handleCurrentChange,
    handleSelectionChange
  };
}
