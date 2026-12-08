import { apiClient } from "@/lib/api-client";
import { AnalysisReport, TailoredCVResponse } from "@/types/api";

export interface StreamEvent {
    type: "chunk" | "done";
    content?: string;
    report_id?: number;
    match_score?: number;
}

export const analysisService = {
    async runAnalysis(jobId: number): Promise<AnalysisReport> {
        const { data } = await apiClient.post<AnalysisReport>(`/analyses/jobs/${jobId}`);
        return data;
    },

    async getJobAnalyses(jobId: number): Promise<AnalysisReport[]> {
        const { data } = await apiClient.get<AnalysisReport[]>(`/analyses/jobs/${jobId}`);
        return data;
    },

    async streamAnalysis(
        jobId: number,
        onChunk: (text: string) => void,
        onDone?: (event: StreamEvent) => void
    ): Promise<void> {
        const baseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
        const token = typeof window !== "undefined" ? localStorage.getItem("skillbridge_token") : null;

        const response = await fetch(`${baseUrl}/analyses/jobs/${jobId}/stream`, {
            method: "POST",
            headers: {
                ...(token ? { Authorization: `Bearer ${token}` } : {}),
            },
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(errorText || `HTTP ${response.status}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
            throw new Error("Trình duyệt không hỗ trợ ReadableStream.");
        }

        const decoder = new TextDecoder("utf-8");
        let buffer = "";

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n\n");
            buffer = lines.pop() || "";

            for (const block of lines) {
                for (const line of block.split("\n")) {
                    if (!line.startsWith("data: ")) continue;
                    const raw = line.slice(6).trim();
                    if (!raw) continue;

                    const parsed = JSON.parse(raw) as StreamEvent;
                    if (parsed.type === "chunk" && parsed.content) {
                        onChunk(parsed.content);
                    } else if (parsed.type === "done") {
                        onDone?.(parsed);
                    }
                }
            }
        }
    },

    async tailorCv(jobId: number): Promise<TailoredCVResponse> {
        const { data } = await apiClient.post<TailoredCVResponse>(
            `/analyses/jobs/${jobId}/tailor-cv`
        );
        return data;
    },

    async exportTailoredDocx(jobId: number, payload?: TailoredCVResponse): Promise<Blob> {
        const { data } = await apiClient.post<Blob>(
            `/analyses/jobs/${jobId}/export-docx`,
            payload ?? null,
            { responseType: "blob" }
        );
        return data;
    },
};
