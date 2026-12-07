import { apiClient } from "@/lib/api-client";
import { AnalysisReport } from "@/types/api";

export const analysisService = {
    async runAnalysis(jobId: number): Promise<AnalysisReport> {
        const { data } = await apiClient.post<AnalysisReport>(`/analyses/jobs/${jobId}`);
        return data;
    },

    async getJobAnalyses(jobId: number): Promise<AnalysisReport[]> {
        const { data } = await apiClient.get<AnalysisReport[]>(`/analyses/jobs/${jobId}`);
        return data;
    },
};