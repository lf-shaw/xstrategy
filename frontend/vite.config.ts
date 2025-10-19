import { getPluginsList } from "./build/plugins";
import { include, exclude } from "./build/optimize";
import { type UserConfigExport, type ConfigEnv, loadEnv } from "vite";
import {
  root,
  alias,
  wrapperEnv,
  pathResolve,
  __APP_INFO__
} from "./build/utils";
import importMetaUrlPlugin from "@codingame/esbuild-import-meta-url-plugin";

export default ({ mode }: ConfigEnv): UserConfigExport => {
  const { VITE_CDN, VITE_PORT, VITE_COMPRESSION, VITE_PUBLIC_PATH } =
    wrapperEnv(loadEnv(mode, root));
  return {
    base: VITE_PUBLIC_PATH,
    root,
    worker: {
      format: "es" // 防止打包错误
    },
    resolve: {
      alias
    },
    // 服务端渲染
    server: {
      // 端口号
      port: VITE_PORT,
      host: "0.0.0.0",
      // 本地跨域代理 https://cn.vitejs.dev/config/server-options.html#server-proxy
      proxy: {
        "/api": {
          target: "http://127.0.0.1:8086",
          changeOrigin: true,
          rewrite: path => path.replace(/^\/api/, "")
        },
        // 提供计算任务进度查询
        "/ws": {
          target: "ws://127.0.0.1:8086", // WebSocket 服务器地址
          ws: true, // 启用 WebSocket 代理
          changeOrigin: true, // 如果目标服务器使用的是虚拟主机名，则需要启用此选项
          // 将所有 xxxx/ws 的请求转发至 target
          rewrite: path => path.replace(/^\/ws/, "")
        },
        // 提供语言服务
        "/lsp": {
          target: "ws://127.0.0.1:3001/ws/pyright", // WebSocket 服务器地址
          ws: true, // 启用 WebSocket 代理
          changeOrigin: true, // 如果目标服务器使用的是虚拟主机名，则需要启用此选项
          // 将所有 xxxx/lsp 的请求转发至 target
          rewrite: path => path.replace(/^\/lsp/, "")
        }
      },
      // 预热文件以提前转换和缓存结果，降低启动期间的初始页面加载时长并防止转换瀑布
      warmup: {
        clientFiles: ["./index.html", "./src/{views,components}/*"]
      }
    },
    plugins: getPluginsList(VITE_CDN, VITE_COMPRESSION),
    // https://cn.vitejs.dev/config/dep-optimization-options.html#dep-optimization-options
    optimizeDeps: {
      esbuildOptions: {
        plugins: [importMetaUrlPlugin]
      },
      include: [
        ...include,
        "codemirror",
        "@codemirror/lsp-client",
        "@codemirror/lang-python",
        "@codemirror/theme-one-dark",
        "@codemirror/autocomplete",
        "@codemirror/commands",
        "@codemirror/search",
        "marked"
      ],
      exclude
    },
    build: {
      // https://cn.vitejs.dev/guide/build.html#browser-compatibility
      target: "es2015",
      sourcemap: false,
      // 消除打包大小超过500kb警告
      chunkSizeWarningLimit: 4000,
      rollupOptions: {
        input: {
          index: pathResolve("./index.html", import.meta.url)
        },
        // 静态资源分类打包
        output: {
          chunkFileNames: "static/js/[name]-[hash].js",
          entryFileNames: "static/js/[name]-[hash].js",
          assetFileNames: "static/[ext]/[name]-[hash].[ext]"
        }
      }
    },
    define: {
      __INTLIFY_PROD_DEVTOOLS__: false,
      __APP_INFO__: JSON.stringify(__APP_INFO__)
    }
  };
};
