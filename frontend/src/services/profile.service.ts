import { apiClient } from "@/lib/api-client";
import { UserProfile } from "@/types/api";

export const profileService = {
    async getMe(): Promise<UserProfile> {
        const { data } = await apiClient.get<UserProfile>("/auth/me/profile");
        return data;
    },

    async updateProfile(payload: {
        full_name?: string | null;
        target_role?: string | null;
        experience_years?: number;
        skills?: string[];
    }): Promise<UserProfile> {
        const { data } = await apiClient.put<UserProfile>("/auth/me/profile", payload);
        return data;
    },

    async uploadCvPdf(file: File): Promise<UserProfile> {
        const formData = new FormData();
        formData.append("file", file);

        const { data } = await apiClient.post<UserProfile>("/auth/me/profile/cv-pdf", formData, {
            headers: { "Content-Type": "multipart/form-data" },
        });
        return data;
    },
};