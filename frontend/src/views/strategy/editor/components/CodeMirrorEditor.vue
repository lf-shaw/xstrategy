<template>
  <div ref="editorContainer" class="editor-container" />
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from "vue";
import { EditorView, basicSetup } from "codemirror";
import { EditorState } from "@codemirror/state";
import { indentUnit } from "@codemirror/language";
import { python as pythonLang } from "@codemirror/lang-python";
import { oneDark } from "@codemirror/theme-one-dark";
import { autocompletion, acceptCompletion } from "@codemirror/autocomplete";
import { indentWithTab } from "@codemirror/commands";
import { marked } from "marked";
import { linter } from "@codemirror/lint";
import { keymap } from "@codemirror/view";
import { defaultKeymap } from "@codemirror/commands";
import { searchKeymap } from "@codemirror/search";
import { LSPClient } from "../lsp";

const props = defineProps({
  modelValue: {
    type: String,
    required: true
  },
  theme: {
    type: String,
    default: "vs-dark"
  },
  fontSize: {
    type: Number,
    default: 16
  },
  suggestFontSize: {
    type: Number,
    default: 16
  },
  lineNumbersMinChars: {
    type: Number,
    default: 2
  },
  readOnly: {
    type: Boolean,
    default: false
  }
});

const emit = defineEmits([
  "update:modelValue",
  "contentChanged",
  "initialized"
]);

const editorContainer = ref<HTMLElement | null>(null);
let editor: EditorView | null = null;
let lspClient: LSPClient | null = null;

// 配置marked选项
marked.setOptions({
  breaks: true,
  gfm: true
});

// 初始化编辑器
const initEditor = async () => {
  if (!editorContainer.value) return;

  // 先尝试连接LSP
  await connectLSP();

  const extensions = [
    basicSetup,
    pythonLang(),
    oneDark,
    autocompletion(),
    linter(() => []),
    keymap.of([
      ...defaultKeymap,
      ...searchKeymap,
      // 自定义Tab键处理：多条目时切换，单条目时插入，无补全时智能缩进
      {
        key: "Tab",
        run: view => {
          // 先尝试接受补全
          if (acceptCompletion(view)) {
            return true;
          }

          // 如果没有补全，使用CodeMirror的智能缩进
          if (indentWithTab && indentWithTab.run) {
            return indentWithTab.run(view);
          }
          return false;
        }
      },
      // 添加Enter键处理：在有补全时插入当前选中的补全项
      {
        key: "Enter",
        run: view => {
          // 如果有补全，插入当前选中的补全项
          if (acceptCompletion(view)) {
            return true;
          }
          // 否则执行默认的换行
          return false;
        }
      },
      // 保持Shift+Tab的减少缩进功能
      {
        key: "Shift-Tab",
        run: view => {
          // 使用CodeMirror的标准减少缩进处理
          if (indentWithTab && indentWithTab.run) {
            return indentWithTab.run(view);
          }
          return false;
        }
      }
    ]),
    // 设置Python缩进为4个空格
    EditorState.tabSize.of(4),
    indentUnit.of("    "), // 4个空格缩进
    // 只读状态
    EditorState.readOnly.of(props.readOnly),
    EditorView.updateListener.of(update => {
      if (update.docChanged) {
        const content = update.state.doc.toString();
        emit("update:modelValue", content);
        emit("contentChanged", content);
      }
    }),
    EditorView.theme({
      "&": {
        height: "100%",
        fontSize: `${props.fontSize}px`,
        position: "relative",
        overflow: "visible"
      },
      ".cm-content": {
        padding: "16px",
        minHeight: "100%"
      },
      ".cm-focused": {
        outline: "none"
      },
      ".cm-editor": {
        outline: "none",
        position: "relative",
        zIndex: "1"
      },
      // 悬停提示样式
      ".cm-tooltip": {
        maxHeight: "400px",
        maxWidth: "80%",
        overflow: "auto",
        zIndex: "9999 !important",
        position: "fixed !important",
        backgroundColor: "#2d2d30 !important",
        border: "1px solid #3c3c3c !important",
        borderRadius: "4px !important",
        boxShadow: "0 4px 12px rgba(0, 0, 0, 0.5) !important",
        wordWrap: "break-word !important",
        "&.cm-tooltip-hover": {
          maxHeight: "400px",
          maxWidth: "80%",
          overflow: "auto",
          zIndex: "9999 !important",
          position: "fixed !important"
        }
      },
      // 补全提示样式
      ".cm-completionInfo": {
        maxHeight: "300px",
        maxWidth: "80%",
        overflow: "auto",
        zIndex: "9999 !important",
        position: "fixed !important",
        backgroundColor: "#2d2d30 !important",
        border: "1px solid #3c3c3c !important",
        borderRadius: "4px !important",
        boxShadow: "0 4px 12px rgba(0, 0, 0, 0.5) !important",
        wordWrap: "break-word !important"
      },
      // 诊断信息样式
      ".cm-diagnostic": {
        maxHeight: "200px",
        maxWidth: "80%",
        overflow: "auto",
        zIndex: "9999 !important",
        position: "fixed !important",
        backgroundColor: "#2d2d30 !important",
        border: "1px solid #3c3c3c !important",
        borderRadius: "4px !important",
        boxShadow: "0 4px 12px rgba(0, 0, 0, 0.5) !important",
        wordWrap: "break-word !important"
      },
      // Markdown内容样式
      ".cm-tooltip .markdown-content": {
        "& h1, & h2, & h3, & h4, & h5, & h6": {
          margin: "8px 0 4px 0",
          color: "#569cd6",
          fontWeight: "bold"
        },
        "& p": {
          margin: "4px 0",
          lineHeight: "1.4"
        },
        "& code": {
          backgroundColor: "#3c3c3c",
          padding: "2px 4px",
          borderRadius: "3px",
          fontFamily: "Consolas, 'Courier New', monospace"
        },
        "& pre": {
          backgroundColor: "#2d2d30",
          padding: "8px",
          borderRadius: "4px",
          overflow: "auto",
          margin: "8px 0"
        },
        "& ul, & ol": {
          margin: "4px 0",
          paddingLeft: "20px"
        },
        "& li": {
          margin: "2px 0"
        },
        "& strong": {
          fontWeight: "bold",
          color: "#d4d4d4"
        },
        "& em": {
          fontStyle: "italic",
          color: "#ce9178"
        },
        "& a": {
          color: "#4ec9b0",
          textDecoration: "underline"
        },
        "& blockquote": {
          borderLeft: "4px solid #4ec9b0",
          paddingLeft: "12px",
          margin: "8px 0",
          fontStyle: "italic",
          color: "#ce9178"
        }
      }
    })
  ];

  // 如果LSP客户端可用，添加LSP扩展
  if (lspClient && lspClient.isConnected) {
    try {
      const lspExtensions = lspClient.getLSPExtensions();
      extensions.push(...lspExtensions);
    } catch (error) {
      console.warn("LSP扩展加载失败，使用基础功能:", error);
    }
  }

  editor = new EditorView({
    doc: props.modelValue,
    extensions,
    parent: editorContainer.value
  });

  // 子组件挂载完成后触发事件
  emit("initialized");
};

// 连接 LSP
const connectLSP = async () => {
  try {
    lspClient = new LSPClient();
    await lspClient.connect();
  } catch (error) {
    console.warn("LSP 连接失败，使用基础功能:", error);
    lspClient = null;
  }
};

// 组件挂载时初始化编辑器
onMounted(() => {
  initEditor();
});

// 组件卸载前清理编辑器实例
onBeforeUnmount(() => {
  if (editor) {
    editor.destroy();
  }
  if (lspClient) {
    lspClient.disconnect();
  }
});

// 监听主题变化
watch(
  () => props.theme,
  newTheme => {
    // CodeMirror 主题切换需要重新创建编辑器
    if (editor) {
      const content = editor.state.doc.toString();
      const position = editor.state.selection.main.head;

      editor.destroy();

      // 重新创建编辑器
      initEditor().then(() => {
        if (editor) {
          editor.dispatch({
            changes: { from: 0, to: editor.state.doc.length, insert: content },
            selection: { anchor: position, head: position }
          });
        }
      });
    }
  }
);

// 监听只读属性 - 只读状态在初始化时设置，运行时不支持动态切换
// 如果需要动态切换只读状态，需要重新创建编辑器实例

// 监听内容变化
watch(
  () => props.modelValue,
  newValue => {
    if (editor && newValue !== editor.state.doc.toString()) {
      const position = editor.state.selection.main.head;

      editor.dispatch({
        changes: { from: 0, to: editor.state.doc.length, insert: newValue },
        selection: { anchor: position, head: position }
      });
    }
  }
);
</script>

<style scoped>
.editor-container {
  width: 100%;
  height: 100%; /* 设置编辑器容器的高度 */
}
</style>
