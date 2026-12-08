"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { profileService } from "@/services/profile.service";
import { Navbar } from "@/components/layout/Navbar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Upload, X, Plus } from "lucide-react";
import { useAuthGuard } from "@/hooks/use-auth-guard";

export default function ProfilePage() {
    const authorized = useAuthGuard();
    const queryClient = useQueryClient();
    const { data: profile, isLoading } = useQuery({
        queryKey: ["me-profile"],
        queryFn: profileService.getMe,
        enabled: authorized,
    });

    const [fullNameDraft, setFullName] = useState<string | null>(null);
    const [targetRoleDraft, setTargetRole] = useState<string | null>(null);
    const [expYearsDraft, setExpYears] = useState<number | null>(null);
    const [skillsDraft, setSkills] = useState<string[] | null>(null);
    const [skillInput, setSkillInput] = useState("");

    const fullName = fullNameDraft ?? profile?.full_name ?? "";
    const targetRole = targetRoleDraft ?? profile?.target_role ?? "";
    const expYears = expYearsDraft ?? profile?.experience_years ?? 0;
    const skills = skillsDraft ?? profile?.skills ?? [];

    const updateMutation = useMutation({
        mutationFn: profileService.updateProfile,
        onSuccess: () => {
            setFullName(null);
            setTargetRole(null);
            setExpYears(null);
            setSkills(null);
            queryClient.invalidateQueries({ queryKey: ["me-profile"] });
            toast.success("Đã cập nhật hồ sơ kỹ năng!");
        },
        onError: () => toast.error("Lỗi khi lưu hồ sơ."),
    });

    const uploadMutation = useMutation({
        mutationFn: profileService.uploadCvPdf,
        onSuccess: () => {
            setSkills(null);
            queryClient.invalidateQueries({ queryKey: ["me-profile"] });
            toast.success("Đã trích xuất CV PDF thành công!");
        },
        onError: () => toast.error("Chỉ hỗ trợ file PDF hợp lệ."),
    });

    const addSkill = () => {
        const cleaned = skillInput.trim().toLowerCase();
        if (cleaned && !skills.includes(cleaned)) {
            setSkills([...skills, cleaned]);
        }
        setSkillInput("");
    };

    if (!authorized) return null;

    if (isLoading) {
        return (
            <div>
                <Navbar />
                <div className="mx-auto max-w-4xl p-6 text-sm text-muted-foreground">Đang tải hồ sơ...</div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-muted/20">
            <Navbar />
            <main className="mx-auto max-w-4xl space-y-6 p-6">
                <Card>
                    <CardHeader>
                        <CardTitle>Tải lên CV định dạng PDF</CardTitle>
                        <CardDescription>
                            Hệ thống tự động trích xuất nội dung văn bản và nhận diện kỹ năng từ CV của bạn
                        </CardDescription>
                    </CardHeader>
                    <CardContent>
                        <label className="flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 transition hover:bg-muted/50">
                            <Upload className="mb-2 h-6 w-6 text-muted-foreground" />
                            <span className="text-sm font-medium">
                                {uploadMutation.isPending ? "Đang phân tích file PDF..." : "Chọn file CV (.pdf) từ máy"}
                            </span>
                            <input
                                type="file"
                                accept=".pdf,application/pdf"
                                className="hidden"
                                disabled={uploadMutation.isPending}
                                onChange={(e) => {
                                    const file = e.target.files?.[0];
                                    if (file) uploadMutation.mutate(file);
                                }}
                            />
                        </label>
                    </CardContent>
                </Card>

                <Card>
                    <CardHeader>
                        <CardTitle>Thông tin ứng viên & Bộ kỹ năng</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        <div className="grid gap-4 sm:grid-cols-3">
                            <div className="space-y-1.5">
                                <label className="text-sm font-medium">Họ và tên</label>
                                <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
                            </div>
                            <div className="space-y-1.5">
                                <label className="text-sm font-medium">Vị trí mục tiêu</label>
                                <Input
                                    placeholder="Backend / AI Engineer"
                                    value={targetRole}
                                    onChange={(e) => setTargetRole(e.target.value)}
                                />
                            </div>
                            <div className="space-y-1.5">
                                <label className="text-sm font-medium">Số năm kinh nghiệm</label>
                                <Input
                                    type="number"
                                    min={0}
                                    value={expYears}
                                    onChange={(e) => setExpYears(Number(e.target.value))}
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-sm font-medium">Kỹ năng hiện có</label>
                            <div className="flex gap-2">
                                <Input
                                    placeholder="Nhập kỹ năng (vd: python, fastapi, docker)..."
                                    value={skillInput}
                                    onChange={(e) => setSkillInput(e.target.value)}
                                    onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), addSkill())}
                                />
                                <Button type="button" variant="secondary" onClick={addSkill}>
                                    <Plus className="mr-1 h-4 w-4" /> Thêm
                                </Button>
                            </div>
                            <div className="flex flex-wrap gap-2 pt-2">
                                {skills.map((skill) => (
                                    <Badge key={skill} variant="secondary" className="gap-1 px-2.5 py-1">
                                        {skill}
                                        <button
                                            type="button"
                                            onClick={() => setSkills(skills.filter((s) => s !== skill))}
                                            className="ml-1 hover:text-destructive"
                                        >
                                            <X className="h-3 w-3" />
                                        </button>
                                    </Badge>
                                ))}
                            </div>
                        </div>

                        <Button
                            onClick={() =>
                                updateMutation.mutate({
                                    full_name: fullName,
                                    target_role: targetRole,
                                    experience_years: expYears,
                                    skills,
                                })
                            }
                            disabled={updateMutation.isPending}
                        >
                            {updateMutation.isPending ? "Đang lưu..." : "Lưu thay đổi"}
                        </Button>
                    </CardContent>
                </Card>

                {profile?.cv_raw_text && (
                    <Card>
                        <CardHeader>
                            <CardTitle className="text-base">Nội dung CV đã trích xuất từ PDF</CardTitle>
                            <CardDescription>
                                Văn bản trích xuất bằng pypdf dùng làm ngữ cảnh đối chiếu với JD
                            </CardDescription>
                        </CardHeader>
                        <CardContent>
                            <details className="rounded-lg border bg-muted/40 p-3">
                                <summary className="cursor-pointer text-sm font-medium">
                                    Xem toàn bộ văn bản trích xuất ({profile.cv_raw_text.length} ký tự)
                                </summary>
                                <pre className="mt-3 max-h-64 overflow-y-auto whitespace-pre-wrap text-xs text-muted-foreground">
                                    {profile.cv_raw_text}
                                </pre>
                            </details>
                        </CardContent>
                    </Card>
                )}
            </main>
        </div>
    );
}