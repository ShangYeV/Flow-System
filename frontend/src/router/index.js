// frontend/src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
// import Test from '../views/test.vue'

// 定义您的路由（暂时可以留空或添加一个首页路由）
const routes = [
  // 示例：一个指向 HomeView 组件的路由
  {
    path: '/',
    name: 'dashboard',
    component: Dashboard
  },
//   {
//     path: '/test',
//     name: 'test',
//     component: Test
//   },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL), // 或者使用 createWebHashHistory
  routes,
})

export default router


// 在 router/index.js 中
// import Test from '../view/test.vue'
// const routes = [
//   { path: '/', component: Test } // 暂时修改为此
// ]