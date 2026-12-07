"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { jobService } from "@/services/job.service";
import { Navbar } from "@/components/layout/Navbar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { ArrowRight, Plus, Search } from "lucide-react";
import { useAuthGuard } from "@/hooks/use-auth-guard";

export default function JobsPage() {
    const authorized = useAuthGuard();
    const queryClient = useQueryClient();
    const [title, setTitle] = useState("");
    const [company, setCompany] = useState("");
    const [rawContent, setRawContent] = useState("");
    const [searchQuery, setSearchQuery] = useState("");
    const [activeSearch, setActiveSearch] = useState("");

    const { data: jobs = [], isLoading } = useQuery({
        queryKey: ["jobs", activeSearch],
        queryFn: () => (activeSearch ? jobService.searchSimilar(activeSearch) : jobService.listJobs()),
        enabled: authorized,
    });

    const createMutation = useMutation({
        mutationFn: jobService.createJob,
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["jobs"] });
            setTitle("");
            setCompany("");
            setRawContent("");
            toast.success("Đã lưu JD và tạo vector embedding!");
        },
        onError: () => toast.error("Không thể tạo JD."),
    });

    if (!authorized) return null;

    return (
        <div className="min-h-screen bg-muted/20">
            <Navbar />
            <main className="mx-auto max-w-6xl space-y-6 p-6">
                <Card>
                    <CardHeader>
                        <CardTitle>Thêm Job Description (JD) mới</CardTitle>
                        <CardDescription>
                            Dán nội dung tuyển dụng để hệ thống tách kỹ năng và nhúng vector 768 chiều
                        </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        <div className="grid gap-4 sm:grid-cols-2">
                            <Input
                                placeholder="Chức danh (vd: Python Backend & AI Engineer)"
                                value={title}
                                onChange={(e) => setTitle(e.target.value)}
                            />
                            <Input
                                placeholder="Công ty (vd: TechCorp Vietnam)"
                                value={company}
                                onChange={(e) => setCompany(e.target.value)}
                            />
                        </div>
                        <Textarea
                            rows={4}
                            placeholder="Dán toàn bộ mô tả công việc, yêu cầu kỹ thuật vào đây..."
                            value={rawContent}
                            onChange={(e) => setRawContent(e.target.value)}
                        />
                        <Button
                            disabled={!title.trim() || !rawContent.trim() || createMutation.isPending}
                            onClick={() => createMutation.mutate({ title, company, raw_content: rawContent })}
                        >
                            <Plus className="mr-2 h-4 w-4" />
                            {createMutation.isPending ? "Đang xử lý..." : "Lưu JD"}
                        </Button>
                    </CardContent>
                </Card>

                <div className="flex flex-col gap-2 sm:flex-row">
                    <Input
                        placeholder="Tìm JD tương đồng theo ngữ nghĩa (pgvector), vd: hệ thống RAG với FastAPI..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        onKeyDown={(e) => e.key === "Enter" && setActiveSearch(searchQuery.trim())}
                    />
                    <Button variant="secondary" onClick={() => setActiveSearch(searchQuery.trim())}>
                        <Search className="mr-2 h-4 w-4" /> Tìm ngữ nghĩa
                    </Button>
                    {activeSearch && (
                        <Button
                            variant="ghost"
                            onClick={() => {
                                setSearchQuery("");
                                setActiveSearch("");
                            }}
                        >
                            Xóa lọc
                        </Button>
                    )}
                </div>

                {isLoading ? (
                    <p className="text-sm text-muted-foreground">Đang tải danh sách JD...</p>
                ) : (
                    <div className="grid gap-4 md:grid-cols-2">
                        {jobs.map((job) => (
                            <Card key={job.id} className="flex flex-col justify-between">
                                <CardHeader>
                                    <CardTitle className="text-lg">{job.title}</CardTitle>
                                    <CardDescription>{job.company || "Chưa rõ công ty"}</CardDescription>
                                </CardHeader>
                                <CardContent className="space-y-4">
                                    <p className="line-clamp-3 text-sm text-muted-foreground">{job.raw_content}</p>
                                    <div className="flex flex-wrap gap-1.5">
                                        {job.extracted_skills.map((s) => (
                                            <Badge key={s} variant="outline">
                                                {s}
                                            </Badge>
                                        ))}
                                    </div>
                                    <Link href={`/jobs/${job.id}`} className="block">
                                        <Button className="w-full" variant="secondary">
                                            Phân tích độ khớp & Lộ trình AI
                                            <ArrowRight className="ml-2 h-4 w-4" />
                                        </Button>
                                    </Link>
                                </CardContent>
                            </Card>
                        ))}
                    </div>
                )}
            </main>
        </div>
    );
}