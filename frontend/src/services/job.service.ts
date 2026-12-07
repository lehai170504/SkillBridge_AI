import { apiClient } from "@/lib/api-client";
import { JobDescription } from "@/types/api";

export const jobService = {
    async listJobs(): Promise<JobDescription[]> {
        const { data } = await apiClient.get<JobDescription[]>("/jobs/");
        return data;
    },

    async getJob(id: number): Promise<JobDescription> {
        const { data } = await apiClient.get<JobDescription>(`/jobs/${id}`);
        return data;
    },

    async createJob(payload: {
        title: string;
        company?: string;
        raw_content: string;
    }): Promise<JobDescription> {
        const { data } = await apiClient.post<JobDescription>("/jobs/", payload);
        return data;
    },

    async searchSimilar(query: string, limit = 5): Promise<JobDescription[]> {
        const { data } = await apiClient.get<JobDescription[]>("/jobs/similar", {
            params: { q: query, limit },
        });
        return data;
    },
};