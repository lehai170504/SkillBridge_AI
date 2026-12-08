import { apiClient } from "@/lib/api-client";
import { InterviewSession } from "@/types/api";

export const interviewService = {
    async startInterview(jobId: number): Promise<InterviewSession> {
        const { data } = await apiClient.post<InterviewSession>(`/interviews/jobs/${jobId}/start`);
        return data;
    },

    async submitAnswer(
        sessionId: number,
        answer: string,
        questionIndex?: number
    ): Promise<InterviewSession> {
        const { data } = await apiClient.post<InterviewSession>(`/interviews/${sessionId}/answer`, {
            answer,
            question_index: questionIndex,
        });
        return data;
    },

    async listJobInterviews(jobId: number): Promise<InterviewSession[]> {
        const { data } = await apiClient.get<InterviewSession[]>(`/interviews/jobs/${jobId}`);
        return data;
    },
};
