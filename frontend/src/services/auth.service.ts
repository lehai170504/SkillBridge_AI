import { apiClient } from "@/lib/api-client";
import { TokenResponse } from "@/types/api";

export const authService = {
    async register(email: string, password: string): Promise<void> {
        await apiClient.post("/auth/register", { email, password });
    },

    async login(email: string, password: string): Promise<TokenResponse> {
        const { data } = await apiClient.post<TokenResponse>("/auth/login", {
            email,
            password,
        });
        localStorage.setItem("skillbridge_token", data.access_token);
        return data;
    },

    logout(): void {
        localStorage.removeItem("skillbridge_token");
    },
};