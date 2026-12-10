import type { DashboardSummary } from '@/types/domain'
import { api } from './http'
export const getDashboardSummary = () => api<DashboardSummary>('/admin/dashboard/summary')
