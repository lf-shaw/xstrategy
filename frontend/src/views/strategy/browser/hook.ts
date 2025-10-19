import { listStrategy, type Strategy } from "@/api/strategy";
import { message } from "@/utils/message";
import { ref } from "vue";
import { toLocalTime } from "@/utils/date";

interface StrategyNode {
  name: string;
  id?: number;
  username?: string;
  description?: string;
  benchmark?: string;
  ds_tag?: string;
  mode?: string;
  status?: string;
  created_at?: string;
  last_run_at?: string;
  children?: StrategyNode[];
}

function buildFileTree(strategies: Strategy[]): Record<string, any> {
  const tree: Record<string, any> = {};

  strategies.forEach(strategy => {
    const parts = strategy.path.split("/").filter(Boolean);
    let current = tree;

    parts.forEach(part => {
      if (!current[part]) {
        current[part] = {};
      }
      current = current[part];
    });

    current[strategy.name] = {
      id: strategy.id,
      path: strategy.path,
      username: strategy.username,
      description: strategy.description,
      benchmark: strategy.benchmark,
      ds_tag: strategy.ds_tag,
      mode: strategy.mode,
      status: strategy.status,
      last_run_at: strategy.last_run_at,
      created_at: strategy.created_at
    };
  });

  return tree;
}

function dictToNode(name: string, tree: Record<string, any>): StrategyNode {
  if (tree.hasOwnProperty("id")) {
    const node: StrategyNode = { name };
    node.id = tree.id;
    node.name = name;
    node.username = tree.username;
    node.ds_tag = tree.ds_tag;
    node.mode = tree.mode;
    node.description = tree.description;
    node.status = tree.status;
    node.created_at = toLocalTime(tree.created_at);
    node.last_run_at = toLocalTime(tree.last_run_at);
    return node;
  }
  // 非文件结点
  else {
    const node: StrategyNode = { name, children: [] };
    for (const key in tree) {
      if (!tree[key].hasOwnProperty("id")) {
        const childNode = dictToNode(key, tree[key]);
        node.children?.push(childNode);
      } else {
        const childNode: StrategyNode = { name };
        const v = tree[key];
        childNode.id = v.id;
        childNode.name = key;
        childNode.username = v.username;
        childNode.description = v.description;
        childNode.ds_tag = v.ds_tag;
        childNode.mode = v.mode;
        childNode.status = v.status;
        childNode.created_at = toLocalTime(v.created_at);
        childNode.last_run_at = toLocalTime(v.last_run_at);
        node.children?.push(childNode);
      }
    }
    if (node.children?.length === 0) {
      delete node.children; // 如果没有子节点，删除 children 属性
    }

    return node;
  }
}

export function convertStrategiesToNestedStructure(
  strategies: Strategy[]
): StrategyNode[] {
  const fileTree = buildFileTree(strategies);
  const nodes: StrategyNode[] = [];

  for (const key in fileTree) {
    nodes.push(dictToNode(key, fileTree[key]));
  }

  return nodes;
}

export const useStrategy = () => {
  const nodes = ref([] as StrategyNode[]);

  async function list_strategies() {
    await listStrategy()
      .then(res => {
        nodes.value = convertStrategiesToNestedStructure(res);
      })
      .catch(error => {
        message(
          `查询策略列表失败 ${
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

  const benchmarks = [
    {
      value: "000300.SH",
      label: "沪深300",
      description: "沪深300价格指数"
    },
    {
      value: "000852.SH",
      label: "中证1000",
      description: "中证1000价格指数"
    },
    {
      value: "000905.SH",
      label: "中证500",
      description: "中证500价格指数"
    }
  ];

  const datasources = [
    {
      value: "ashare",
      label: "中国A股",
      description: "中国A股复权日度行情源"
    },
    {
      value: "futures",
      label: "中国期货",
      description: "国内的主力期货合约行情源"
    }
  ];

  const modes = [
    {
      value: "SINGLE",
      label: "SINGLE",
      description: "每次只处理一条数据"
    },
    {
      value: "BATCH",
      label: "BATCH",
      description: "每次处理同一时间的行情"
    }
  ];
  return {
    nodes,
    benchmarks,
    datasources,
    modes,
    list_strategies
  };
};
