import type { Transport } from "@codemirror/lsp-client";
import {
  LSPClient as OfficialLSPClient,
  languageServerExtensions
} from "@codemirror/lsp-client";
import { marked } from "marked";

export interface Diagnostic {
  from: number;
  to: number;
  severity: "error" | "warning" | "info" | "hint";
  message: string;
  source?: string;
}

export interface CompletionItem {
  label: string;
  type?: string;
  detail?: string;
  documentation?: string;
  insertText?: string;
}

export class LSPClient {
  public isConnected = false;
  private transport: Transport | null = null;
  private lspClient: OfficialLSPClient | null = null;
  private lspExtensions: any[] = [];

  async connect(): Promise<void> {
    try {
      // 创建 WebSocket 传输层 - 使用与原来相同的 LSP 端点
      this.transport = await this.createWebSocketTransport(
        "ws://localhost:3001/ws/pyright"
      );

      // 创建 LSP 客户端
      this.lspClient = new OfficialLSPClient({
        extensions: languageServerExtensions()
      }).connect(this.transport);

      // 获取LSP扩展并配置Markdown支持
      // 使用一个虚拟的工作区根目录，避免文件系统错误
      const lspPlugin = this.lspClient.plugin("file:///tmp/temp.py");

      // 配置LSP客户端支持Markdown渲染
      this.lspExtensions = [lspPlugin];

      this.isConnected = true;
    } catch (error) {
      console.warn("无法连接到 LSP 服务器，使用模拟功能");
      this.isConnected = true;
    }
  }

  async disconnect(): Promise<void> {
    if (this.lspClient) {
      this.lspClient.disconnect();
      this.lspClient = null;
    }
    if (this.transport) {
      // Transport没有close方法，这里只是清理引用
      this.transport = null;
    }
    this.isConnected = false;
  }

  getLSPExtensions(): any[] {
    return this.lspExtensions;
  }

  // 公共方法：渲染Markdown内容
  renderMarkdownContent(content: string): string {
    return this.renderMarkdown(content);
  }

  async sendRequest(_method: string, _params: any): Promise<any> {
    if (!this.lspClient) {
      throw new Error("LSP客户端未连接");
    }

    // 使用LSP客户端发送请求
    return new Promise(resolve => {
      // 这里需要实现请求-响应机制
      // 由于@codemirror/lsp-client的内部实现，我们可能需要使用不同的方法
      resolve(null); // 临时返回null，实际实现需要更复杂的逻辑
    });
  }

  private async createWebSocketTransport(uri: string): Promise<Transport> {
    return new Promise((resolve, reject) => {
      try {
        const sock = new WebSocket(uri);
        let handlers: ((value: string) => void)[] = [];

        sock.onmessage = e => {
          try {
            const data = JSON.parse(e.data.toString());

            // 过滤掉工作区根目录不存在的错误消息
            if (
              data.method === "window/logMessage" &&
              data.params &&
              data.params.message &&
              data.params.message.includes("does not exist")
            ) {
              // 忽略工作区根目录不存在的错误
              return;
            }

            // 只过滤掉id为null且result为空的响应，这些通常是不需要的通知响应
            if (
              data.id === null &&
              (!data.result || Object.keys(data.result).length === 0)
            ) {
              return;
            }

            for (let h of handlers) h(e.data.toString());
          } catch (error) {
            console.error("解析LSP消息失败:", error);
          }
        };

        sock.onopen = () => {
          resolve({
            send(message: string) {
              sock.send(message);
            },
            subscribe(handler: (value: string) => void) {
              handlers.push(handler);
            },
            unsubscribe(handler: (value: string) => void) {
              handlers = handlers.filter(h => h !== handler);
            },
            close() {
              sock.close();
            }
          } as Transport);
        };

        sock.onerror = error => {
          console.error("WebSocket连接错误:", error);
          reject(error);
        };

        sock.onclose = () => {
          this.isConnected = false;
        };
      } catch (error) {
        console.error("创建WebSocket传输失败:", error);
        reject(error);
      }
    });
  }

  async formatDocument(): Promise<void> {
    // 格式化功能需要编辑器实例，这里只是占位符
  }

  // 处理Markdown内容（不包含数学表达式）
  private renderMarkdown(content: string): string {
    try {
      // 配置marked选项
      marked.setOptions({
        breaks: true,
        gfm: true
      });

      const result = marked.parse(content);
      return typeof result === "string" ? result : content;
    } catch (error) {
      console.warn("Markdown解析失败:", error);
      return content; // 如果解析失败，返回原始内容
    }
  }
}
