import { getToken } from '@/utils/auth'
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
        {
            path: '/register',
            name: 'Register',
            component: () => import('@/layouts/Register.vue'),
        },
        {
            path: '/login',
            name: 'Login',
            component: () => import('@/layouts/Login.vue'),
        },
        {
            path: '/',
            name: 'Layout',
            redirect: { name: 'Home' },
            component: () => import('@/layouts/Layout.vue'),
            children: [
                {
                    path: 'home',
                    name: 'Home',

                    component: () => import('@/views/Home.vue'),
                },
                {
                    path: 'lab-equipment',
                    name: 'LabEquipment',
                    component: () => import('@/views/LabEquipment.vue'),
                },
                {
                    path: 'lablist',
                    name: 'LabList',
                    component: () => import('@/views/LabList.vue'),
                },
                {
                    path: 'lab',
                    name: 'Lab',
                    component: () => import('@/views/Lab.vue'),
                },
                {
                    path: 'agent',
                    name: 'Agent',
                    component: () => import('@/views/Agent.vue'),
                },
                {
                    path: 'equipment',
                    name: 'Equipment',
                    component: () => import('@/views/Equipment.vue'),
                },
                {
                    path: 'user',
                    name: 'User',
                    component: () => import('@/views/User.vue'),
                },
                {
                    path: 'profile',
                    name: 'Profile',
                    component: () => import('@/views/Profile.vue'),
                },
                {
                    path: 'my-reservation',
                    name: 'MyReservation',
                    component: () => import('@/views/MyReservation.vue'),
                },
                {
                    path: 'audit-reservation',
                    name: 'AuditReservation',
                    component: () => import('@/views/AuditReservation.vue'),
                },
                {
                    path: 'password',
                    name: 'Password',
                    component: () => import('@/views/Password.vue'),
                },
            ],
        },
    ],
})

router.beforeEach((to, from) => {
    const token = getToken()
    if (to.path === '/login' || to.path === '/register') {
        return true
    } else {
        return token ? true : '/login'
    }
})

export default router
