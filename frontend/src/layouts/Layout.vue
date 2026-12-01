<template>
    <div>
        <el-container style="min-height: 100vh">
            <el-header
                style="
                    display: flex;
                    align-items: center;
                    border-bottom: 1px sold #ddd;
                    background-color: #fff;
                "
            >
                <div
                    style="
                        flex: 1;
                        display: flex;
                        align-items: center;
                        font-size: 24px;
                        font-weight: bold;
                    "
                >
                    <img
                        src="@/assets/imgs/logo.png"
                        alt=""
                        style="width: 40px; border-radius: 0.5"
                    />
                    <div style="margin-left: 5px">实验室预约系统</div>
                </div>
                <div>
                    <el-dropdown @command="handleCommand">
                        <div style="display: flex; align-items: center; gap: 8px; cursor: pointer">
                            <img
                                v-if="userInfo?.avatar"
                                :src="userInfo.avatar"
                                style="
                                    width: 30px;
                                    height: 30px;
                                    flex-shrink: 0;
                                    border-radius: 50%;
                                    object-fit: cover;
                                "
                                alt=""
                            />
                            <span>{{ userInfo?.name }}</span>
                        </div>
                        <template #dropdown>
                            <el-dropdown-menu>
                                <el-dropdown-item command="handleProfile"
                                    >个人中心</el-dropdown-item
                                >
                                <el-dropdown-item command="handlePassword"
                                    >修改密码</el-dropdown-item
                                >
                                <el-dropdown-item command="handleLogout">退出登录</el-dropdown-item>
                            </el-dropdown-menu>
                        </template>
                    </el-dropdown>
                </div>
            </el-header>
            <el-container>
                <el-aside width="220px">
                    <el-menu router style="height: 100%" :default-active="$route.path">
                        <el-menu-item index="/home">
                            <el-icon> <icon-menu /></el-icon>
                            <span>系统首页</span>
                        </el-menu-item>
                        <el-menu-item index="/lablist">
                            <el-icon>
                                <OfficeBuilding />
                            </el-icon>
                            <span>实验室列表</span>
                        </el-menu-item>
                        <el-menu-item index="/my-reservation">
                            <el-icon>
                                <Tickets />
                            </el-icon>
                            <span>{{ userInfo?.role === 'admin' ? '全部预约' : '我的预约'}}</span>
                        </el-menu-item>
                        <el-menu-item index="/agent">
                            <el-icon>
                                <ChatDotRound />
                            </el-icon>
                            <span>AI智能助手</span>
                        </el-menu-item>
                        <el-menu-item v-if="userInfo?.role === 'admin'" index="/audit-reservation">
                            <el-icon>
                                <DocumentChecked />
                            </el-icon>
                            <span>预约审核</span>
                        </el-menu-item>
                        <el-menu-item v-if="userInfo?.role === 'admin'" index="/lab">
                            <el-icon>
                                <House />
                            </el-icon>
                            <span>实验室管理</span>
                        </el-menu-item>
                        <el-menu-item v-if="userInfo?.role === 'admin'" index="/equipment">
                            <el-icon>
                                <Setting />
                            </el-icon>
                            <span>设备列表管理</span>
                        </el-menu-item>
                        <el-menu-item v-if="userInfo?.role === 'admin'" index="/user">
                            <el-icon>
                                <User />
                            </el-icon>
                            <span>用户管理</span>
                        </el-menu-item>
                    </el-menu>
                </el-aside>
                <el-main><router-view /></el-main>
            </el-container>
        </el-container>
    </div>
</template>

<script setup lang="ts">
import router from '@/router'
import { logout } from '@/utils/auth'
import { useUser } from '@/utils/user'
import {
    Menu as IconMenu,
    House,
    Setting,
    User,
    OfficeBuilding,
    DocumentChecked,
    Tickets,
    ChatDotRound,
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const handleCommand = (command: string) => {
    if (command === 'handleLogout') {
        logout()
        ElMessage.success('您已退出登录')
        router.push('/login')
    } else if (command === 'handleProfile') {
        router.push('/profile')
    } else if (command === 'handlePassword') {
        router.push('/password')
    }
}

const { userInfo } = useUser()
</script>
