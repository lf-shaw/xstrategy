<template>
  <teleport to="body">
    <!-- 遮罩层 -->
    <div
      v-show="visible"
      class="window-overlay"
      :style="{ zIndex: zIndex - 1 }"
    />

    <!-- 窗口 -->
    <div
      v-show="visible"
      class="my-window"
      :style="{
        left: x + 'px',
        top: y + 'px',
        width: width + 'px',
        height: height + 'px',
        zIndex: zIndex
      }"
      @mousedown="bringToFront"
    >
      <div class="header" @mousedown="startDrag">
        <span>{{ title }}</span>
        <el-button text size="small" @click="close">✕</el-button>
      </div>
      <div class="content">
        <slot />
      </div>
      <div class="resizer" @mousedown="startResize" />
      <!-- 最小尺寸提示 -->
      <div
        v-if="width <= MIN_WIDTH || height <= MIN_HEIGHT"
        class="min-size-warning"
      >
        <span>已达到最小尺寸</span>
      </div>
    </div>
  </teleport>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from "vue";

const props = defineProps<{
  title: string;
  visible: boolean;
}>();

const emit = defineEmits<{
  "update:visible": [value: boolean];
  resize: [size: { width: number; height: number }];
}>();

const x = ref(200);
const y = ref(150);
const width = ref(1000); // 增加初始宽度
const height = ref(700); // 增加初始高度
const zIndex = ref(1000);

// 拖拽相关状态
const dragging = ref(false);
const dragStartX = ref(0);
const dragStartY = ref(0);
const startLeft = ref(0);
const startTop = ref(0);

// 缩放相关状态
const resizing = ref(false);
const resizeStartX = ref(0);
const resizeStartY = ref(0);
const startWidth = ref(0);
const startHeight = ref(0);

// 最小尺寸限制 - 确保内容不被过度挤压
const MIN_WIDTH = 800; // 增加最小宽度，确保控制面板和图表有足够空间
const MIN_HEIGHT = 600; // 增加最小高度，确保图表有足够显示空间

function bringToFront() {
  zIndex.value = Date.now(); // 简单提升层级
}

function startDrag(e: MouseEvent) {
  if (
    e.target === e.currentTarget ||
    (e.target as HTMLElement).closest(".header")
  ) {
    dragging.value = true;
    dragStartX.value = e.clientX;
    dragStartY.value = e.clientY;
    startLeft.value = x.value;
    startTop.value = y.value;

    document.addEventListener("mousemove", onDragMove);
    document.addEventListener("mouseup", onDragUp);
    e.preventDefault();
  }
}

function onDragMove(e: MouseEvent) {
  if (!dragging.value) return;

  const deltaX = e.clientX - dragStartX.value;
  const deltaY = e.clientY - dragStartY.value;

  x.value = Math.max(
    0,
    Math.min(window.innerWidth - width.value, startLeft.value + deltaX)
  );
  y.value = Math.max(
    0,
    Math.min(window.innerHeight - height.value, startTop.value + deltaY)
  );
}

function onDragUp() {
  dragging.value = false;
  document.removeEventListener("mousemove", onDragMove);
  document.removeEventListener("mouseup", onDragUp);
}

function startResize(e: MouseEvent) {
  resizing.value = true;
  resizeStartX.value = e.clientX;
  resizeStartY.value = e.clientY;
  startWidth.value = width.value;
  startHeight.value = height.value;

  document.addEventListener("mousemove", onResizeMove);
  document.addEventListener("mouseup", onResizeUp);
  e.preventDefault();
}

function onResizeMove(e: MouseEvent) {
  if (!resizing.value) return;

  const deltaX = e.clientX - resizeStartX.value;
  const deltaY = e.clientY - resizeStartY.value;

  const newWidth = Math.max(MIN_WIDTH, startWidth.value + deltaX);
  const newHeight = Math.max(MIN_HEIGHT, startHeight.value + deltaY);

  // 确保窗口不会超出屏幕边界
  if (x.value + newWidth > window.innerWidth) {
    width.value = Math.max(MIN_WIDTH, window.innerWidth - x.value);
  } else {
    width.value = newWidth;
  }

  if (y.value + newHeight > window.innerHeight) {
    height.value = Math.max(MIN_HEIGHT, window.innerHeight - y.value);
  } else {
    height.value = newHeight;
  }
}

function onResizeUp() {
  resizing.value = false;
  document.removeEventListener("mousemove", onResizeMove);
  document.removeEventListener("mouseup", onResizeUp);

  // 触发resize事件，让父组件知道尺寸变化
  nextTick(() => {
    emit("resize", { width: width.value, height: height.value });
  });
}

function close() {
  emit("update:visible", false);
}

// 居中显示
function centerWindow() {
  // 确保窗口不会超出屏幕边界
  const maxX = Math.max(0, window.innerWidth - width.value);
  const maxY = Math.max(0, window.innerHeight - height.value);

  x.value = Math.max(0, Math.min(maxX, (window.innerWidth - width.value) / 2));
  y.value = Math.max(
    0,
    Math.min(maxY, (window.innerHeight - height.value) / 2)
  );
}

// 监听窗口大小变化，确保窗口不会超出屏幕
function handleWindowResize() {
  if (x.value + width.value > window.innerWidth) {
    x.value = Math.max(0, window.innerWidth - width.value);
  }
  if (y.value + height.value > window.innerHeight) {
    y.value = Math.max(0, window.innerHeight - height.value);
  }
}

onMounted(() => {
  window.addEventListener("resize", handleWindowResize);
  // 初始居中
  centerWindow();
});

onUnmounted(() => {
  window.removeEventListener("resize", handleWindowResize);
  document.removeEventListener("mousemove", onDragMove);
  document.removeEventListener("mouseup", onDragUp);
  document.removeEventListener("mousemove", onResizeMove);
  document.removeEventListener("mouseup", onResizeUp);
});
</script>

<style scoped>
@keyframes fade-in-out {
  0% {
    opacity: 0;
    transform: translate(-50%, -50%) scale(0.8);
  }

  20% {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
  }

  80% {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
  }

  100% {
    opacity: 0;
    transform: translate(-50%, -50%) scale(0.8);
  }
}

.window-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgb(0 0 0 / 30%);
}

.my-window {
  position: fixed;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  box-shadow: 0 6px 12px rgb(0 0 0 / 20%);
}

.my-window .header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  cursor: move;
  user-select: none;
  background: var(--el-bg-color-page);
  border-bottom: 1px solid var(--el-border-color);
}

.my-window .header span {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.my-window .content {
  flex: 1;
  min-height: 0;
  padding: 0;
  overflow: auto;
}

.my-window .resizer {
  position: absolute;
  right: 4px;
  bottom: 4px;
  width: 14px;
  height: 14px;
  cursor: se-resize;
  background: linear-gradient(
    -45deg,
    transparent 30%,
    var(--el-border-color) 30%,
    var(--el-border-color) 50%,
    transparent 50%,
    transparent 70%,
    var(--el-border-color) 70%
  );
  opacity: 0.6;
  transition: opacity 0.2s ease;
}

.my-window .resizer:hover {
  background: linear-gradient(
    -45deg,
    transparent 30%,
    var(--el-color-primary) 30%,
    var(--el-color-primary) 50%,
    transparent 50%,
    transparent 70%,
    var(--el-color-primary) 70%
  );
  opacity: 1;
}

/* 最小尺寸提示 */
.min-size-warning {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: 1000;
  padding: 8px 16px;
  font-size: 12px;
  font-weight: 500;
  color: #856404;
  pointer-events: none;
  background: rgb(255 193 7 / 90%);
  border-radius: 4px;
  box-shadow: 0 2px 8px rgb(0 0 0 / 15%);
  transform: translate(-50%, -50%);
  animation: fade-in-out 2s ease-in-out;
}

/* 遮罩层 */
</style>
