"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { authService } from "@/services/auth.service";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";

export default function RegisterPage() {
    const router = useRouter();
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        try {
            await authService.register(email, password);
            await authService.login(email, password);
            toast.success("Tạo tài khoản thành công!");
            router.push("/profile");
        } catch {
            toast.error("Không thể đăng ký. Email có thể đã được sử dụng.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="flex min-h-screen items-center justify-center p-4">
            <Card className="w-full max-w-md">
                <CardHeader>
                    <CardTitle className="text-2xl">Tạo tài khoản SkillBridge AI</CardTitle>
                    <CardDescription>Bắt đầu phân tích CV và lộ trình lấp lỗ hổng kỹ năng</CardDescription>
                </CardHeader>
                <CardContent>
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div className="space-y-1.5">
                            <label className="text-sm font-medium">Email</label>
                            <Input
                                type="email"
                                placeholder="you@example.com"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                            />
                        </div>
                        <div className="space-y-1.5">
                            <label className="text-sm font-medium">Mật khẩu (tối thiểu 8 ký tự)</label>
                            <Input
                                type="password"
                                minLength={8}
                                placeholder="••••••••"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                required
                            />
                        </div>
                        <Button type="submit" className="w-full" disabled={loading}>
                            {loading ? "Đang tạo tài khoản..." : "Đăng ký"}
                        </Button>
                        <p className="text-center text-sm text-muted-foreground">
                            Đã có tài khoản?{" "}
                            <Link href="/login" className="font-medium text-primary underline">
                                Đăng nhập
                            </Link>
                        </p>
                    </form>
                </CardContent>
            </Card>
        </div>
    );
}