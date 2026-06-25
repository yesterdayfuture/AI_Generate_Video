<template>
  <Layout>
    <div class="home-page">
      <section class="hero-banner">
        <div class="hero-copy">
          <div class="eyebrow">AI Content Studio / Command Center</div>
          <h2 class="page-title">欢迎回来，{{ authStore.user?.nickname || authStore.user?.username }}</h2>
          <p class="page-desc">将创意、脚本、模型与生成任务统一在一个沉浸式创作工作台中。</p>
          <div class="hero-actions">
            <el-button type="primary" size="large" @click="$router.push('/scripts')">开始创作</el-button>
            <el-button size="large" @click="$router.push('/generation')">进入生成中心</el-button>
          </div>
        </div>
        <div class="hero-visual">
          <div class="visual-card pulse-card">
            <div class="visual-label">System Status</div>
            <div class="visual-value">ONLINE</div>
            <div class="visual-sub">Rendering pipelines are ready</div>
          </div>
          <div class="floating-metric metric-a">
            <span>脚本润色</span>
            <strong>AI Draft</strong>
          </div>
          <div class="floating-metric metric-b">
            <span>任务调度</span>
            <strong>Queue Live</strong>
          </div>
        </div>
      </section>

      <section class="stats-grid">
        <el-card class="stat-card">
          <div class="stat-title">创作流</div>
          <div class="stat-value">脚本 → 模型 → 生成</div>
          <div class="stat-desc">统一工作流帮助你快速从想法进入成片。</div>
        </el-card>
        <el-card class="stat-card accent">
          <div class="stat-title">实时能力</div>
          <div class="stat-value">SSE + Celery</div>
          <div class="stat-desc">任务状态、日志与结果同步刷新。</div>
        </el-card>
        <el-card class="stat-card">
          <div class="stat-title">模型资产</div>
          <div class="stat-value">可配置 API</div>
          <div class="stat-desc">OpenAI 兼容接口、API Key、默认参数都可统一管理。</div>
        </el-card>
      </section>

      <section class="quick-actions">
        <div class="section-header">
          <h3>快捷入口</h3>
          <span>Start with one click</span>
        </div>
        <div class="action-grid">
          <el-card class="action-card" shadow="hover" @click="$router.push('/scripts')">
            <div class="action-icon">📝</div>
            <h3>脚本创作</h3>
            <p>输入创意文本，AI 自动润色为专业导演脚本</p>
          </el-card>
          <el-card class="action-card" shadow="hover" @click="$router.push('/generation')">
            <div class="action-icon">🎨</div>
            <h3>内容生成</h3>
            <p>选择脚本和模型，生成图片或视频内容</p>
          </el-card>
          <el-card class="action-card" shadow="hover" @click="$router.push('/workflows')">
            <div class="action-icon">🔀</div>
            <h3>工作流编排</h3>
            <p>可视化拖拽构建自定义生成流程</p>
          </el-card>
          <el-card class="action-card" shadow="hover" @click="$router.push('/tasks')">
            <div class="action-icon">📋</div>
            <h3>任务中心</h3>
            <p>查看所有生成任务的实时进度</p>
          </el-card>
        </div>
      </section>
    </div>
  </Layout>
</template>

<script setup>
import Layout from './Layout.vue'
import { useAuthStore } from '@/stores/auth'
const authStore = useAuthStore()
</script>

<style scoped>
.home-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}
.hero-banner {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 20px;
  padding: 28px;
  border-radius: 28px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background:
    linear-gradient(135deg, rgba(16, 23, 49, 0.92), rgba(13, 20, 43, 0.76)),
    radial-gradient(circle at right top, rgba(32, 227, 255, 0.18), transparent 28%);
  box-shadow: var(--shadow-glow);
  position: relative;
  overflow: hidden;
}
.hero-banner::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(115deg, transparent 20%, rgba(124, 92, 255, 0.08), transparent 78%);
  pointer-events: none;
}
.eyebrow {
  color: var(--cyan-color);
  font-size: 12px;
  letter-spacing: 2px;
  text-transform: uppercase;
  margin-bottom: 10px;
}
.page-title {
  font-size: clamp(28px, 3vw, 40px);
  line-height: 1.1;
  margin-bottom: 12px;
}
.page-desc {
  max-width: 620px;
  font-size: 15px;
  line-height: 1.8;
  margin-bottom: 24px;
}
.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.hero-visual {
  position: relative;
  min-height: 240px;
}
.visual-card {
  position: absolute;
  right: 10px;
  top: 14px;
  width: 220px;
  padding: 20px;
  border-radius: 22px;
  border: 1px solid rgba(32, 227, 255, 0.22);
  background: rgba(9, 14, 31, 0.76);
  backdrop-filter: blur(18px);
}
.pulse-card {
  animation: floatCard 6s ease-in-out infinite;
}
.visual-label {
  color: var(--text-muted);
  font-size: 12px;
  margin-bottom: 8px;
}
.visual-value {
  font-size: 32px;
  font-weight: 900;
  letter-spacing: 1px;
  color: var(--success-color);
}
.visual-sub {
  margin-top: 10px;
  color: var(--text-secondary);
  font-size: 13px;
}
.floating-metric {
  position: absolute;
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(124, 92, 255, 0.12);
  border: 1px solid rgba(124, 92, 255, 0.22);
  backdrop-filter: blur(12px);
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.floating-metric span {
  color: var(--text-muted);
  font-size: 12px;
}
.floating-metric strong {
  font-size: 14px;
}
.metric-a {
  left: 20px;
  bottom: 20px;
}
.metric-b {
  right: 40px;
  bottom: 0;
  background: rgba(32, 227, 255, 0.12);
  border-color: rgba(32, 227, 255, 0.22);
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.stat-card {
  padding: 22px;
  border-radius: 22px;
}
.stat-card.accent {
  background: linear-gradient(135deg, rgba(124, 92, 255, 0.24), rgba(32, 227, 255, 0.12));
}
.stat-title {
  color: var(--text-secondary);
  font-size: 12px;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  margin-bottom: 10px;
}
.stat-value {
  font-size: 20px;
  font-weight: 800;
  margin-bottom: 8px;
}
.stat-desc {
  color: var(--text-secondary);
  line-height: 1.7;
  font-size: 14px;
}
.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}
.section-header h3 {
  font-size: 18px;
}
.section-header span {
  color: var(--text-muted);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 1.5px;
}
.action-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.action-card {
  min-height: 168px;
  padding: 22px;
  border-radius: 22px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
}
.action-card::after {
  content: '';
  position: absolute;
  inset: auto -12% -20% auto;
  width: 180px;
  height: 180px;
  background: radial-gradient(circle, rgba(32, 227, 255, 0.12), transparent 70%);
  pointer-events: none;
}
.action-icon {
  font-size: 32px;
  margin-bottom: 12px;
}
.action-card h3 {
  margin-bottom: 8px;
  font-size: 18px;
}
.action-card p {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.7;
}
@keyframes floatCard {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-8px); }
}
@media (max-width: 1100px) {
  .hero-banner,
  .stats-grid,
  .action-grid {
    grid-template-columns: 1fr;
  }
  .hero-visual {
    min-height: 210px;
  }
  .visual-card {
    right: 0;
  }
}
</style>
