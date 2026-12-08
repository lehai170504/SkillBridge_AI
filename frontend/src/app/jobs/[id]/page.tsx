"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { jobService } from "@/services/job.service";
import { analysisService } from "@/services/analysis.service";
import { TailoredCVResponse } from "@/types/api";
import { Navbar } from "@/components/layout/Navbar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";
import {
    CheckCircle2,
    AlertTriangle,
    Sparkles,
    Radio,
    Loader2,
    FileText,
    Download,
    ArrowRight,
    MessageSquare,
} from "lucide-react";

function highlightKeywords(text: string, keywords: string[]) {
    if (!keywords.length) return text;
    const escaped = keywords
        .filter((kw) => kw.trim().length > 0)
        .map((kw) => kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    if (!escaped.length) return text;

    const regex = new RegExp(`(${escaped.join("|")})`, "gi");
    const parts = text.split(regex);
    return parts.map((part, idx) =>
        escaped.some((kw) => new RegExp(`^${kw}$`, "i").test(part)) ? (
            <mark
                key={idx}
                className="rounded bg-emerald-100 px-1 font-medium text-emerald-900 dark:bg-emerald-900/40 dark:text-emerald-200"
            >
                {part}
            </mark>
        ) : (
            part
        )
    );
}

function JobDetailContent() {
    const params = useParams<{ id: string }>();
    const jobId = Number(params.id);
    const queryClient = useQueryClient();

    const { data: job } = useQuery({
        queryKey: ["job", jobId],
        queryFn: () => jobService.getJob(jobId),
        enabled: !Number.isNaN(jobId),
    });

    const { data: reports = [] } = useQuery({
        queryKey: ["job-analyses", jobId],
        queryFn: () => analysisService.getJobAnalyses(jobId),
        enabled: !Number.isNaN(jobId),
    });

    const [activeTab, setActiveTab] = useState<"gap" | "tailor">("gap");
    const [isStreaming, setIsStreaming] = useState(false);
    const [streamedText, setStreamedText] = useState("");
    const [tailoredCv, setTailoredCv] = useState<TailoredCVResponse | null>(null);
    const [isDownloadingDocx, setIsDownloadingDocx] = useState(false);

    const analyzeMutation = useMutation({
        mutationFn: () => analysisService.runAnalysis(jobId),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["job-analyses", jobId] });
            toast.success("Gemini đã hoàn tất phân tích CV vs JD!");
        },
        onError: () => toast.error("Không thể chạy phân tích AI."),
    });

    const handleStreamAnalysis = async () => {
        if (Number.isNaN(jobId) || isStreaming) return;
        setIsStreaming(true);
        setStreamedText("");
        try {
            await analysisService.streamAnalysis(
                jobId,
                (chunk) => setStreamedText((prev) => prev + chunk),
                () => {
                    queryClient.invalidateQueries({ queryKey: ["job-analyses", jobId] });
                    toast.success("Đã hoàn tất phân tích trực tiếp và lưu báo cáo!");
                }
            );
        } catch {
            toast.error("Không thể stream phân tích AI. Vui lòng kiểm tra CV hoặc kết nối.");
        } finally {
            setIsStreaming(false);
        }
    };

    const tailorMutation = useMutation({
        mutationFn: () => analysisService.tailorCv(jobId),
        onSuccess: (data) => {
            setTailoredCv(data);
            toast.success("Đã tạo bản CV tối ưu ATS cho JD này!");
        },
        onError: () => toast.error("Không thể tối ưu CV. Vui lòng cập nhật CV trước."),
    });

    const handleDownloadDocx = async () => {
        if (Number.isNaN(jobId) || isDownloadingDocx) return;
        setIsDownloadingDocx(true);
        try {
            const blob = await analysisService.exportTailoredDocx(jobId, tailoredCv ?? undefined);
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = `tailored-cv-job-${jobId}.docx`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);
            toast.success("Đã tải xuống file CV (.docx)!");
        } catch {
            toast.error("Không thể xuất file CV (.docx).");
        } finally {
            setIsDownloadingDocx(false);
        }
    };

    const latestReport = reports[0];

    return (
        <div className="min-h-screen bg-muted/20">
            <Navbar />
            <main className="mx-auto max-w-5xl space-y-6 p-6">
                <Card>
                    <CardHeader className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                        <div>
                            <CardTitle className="text-2xl">{job?.title || "Chi tiết công việc"}</CardTitle>
                            <CardDescription>{job?.company}</CardDescription>
                        </div>
                        <div className="flex flex-wrap gap-2">
                            <Button
                                variant="secondary"
                                onClick={handleStreamAnalysis}
                                disabled={isStreaming || analyzeMutation.isPending}
                            >
                                {isStreaming ? (
                                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                ) : (
                                    <Radio className="mr-2 h-4 w-4" />
                                )}
                                {isStreaming ? "Đang stream từ Gemini..." : "Phân tích trực tiếp (Stream AI)"}
                            </Button>
                            <Button
                                onClick={() => analyzeMutation.mutate()}
                                disabled={analyzeMutation.isPending || isStreaming}
                            >
                                <Sparkles className="mr-2 h-4 w-4" />
                                {analyzeMutation.isPending ? "Gemini đang phân tích..." : "Chạy phân tích AI mới"}
                            </Button>
                            <Link href={`/jobs/${jobId}/interview`}>
                                <Button variant="outline">
                                    <MessageSquare className="mr-2 h-4 w-4" />
                                    Phòng phỏng vấn AI
                                </Button>
                            </Link>
                        </div>
                    </CardHeader>
                    <CardContent>
                        <p className="whitespace-pre-line text-sm text-muted-foreground">{job?.raw_content}</p>
                    </CardContent>
                </Card>

                <div className="flex flex-wrap gap-2 border-b pb-3">
                    <Button
                        variant={activeTab === "gap" ? "default" : "ghost"}
                        onClick={() => setActiveTab("gap")}
                    >
                        <Sparkles className="mr-2 h-4 w-4" />
                        Phân tích Gap & Lộ trình
                    </Button>
                    <Button
                        variant={activeTab === "tailor" ? "default" : "ghost"}
                        onClick={() => setActiveTab("tailor")}
                    >
                        <FileText className="mr-2 h-4 w-4" />
                        Tối ưu CV cho JD này
                    </Button>
                </div>

                {activeTab === "tailor" && (
                    <div className="space-y-6">
                        <Card>
                            <CardHeader className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                                <div>
                                    <CardTitle>Tối ưu & Viết lại CV chuẩn ATS</CardTitle>
                                    <CardDescription>
                                        Gemini viết lại từng gạch đầu dòng từ CV gốc để khớp từ khóa JD mà không bịa đặt thông tin
                                    </CardDescription>
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    <Button
                                        onClick={() => tailorMutation.mutate()}
                                        disabled={tailorMutation.isPending}
                                    >
                                        {tailorMutation.isPending ? (
                                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                        ) : (
                                            <Sparkles className="mr-2 h-4 w-4" />
                                        )}
                                        {tailorMutation.isPending ? "Đang tối ưu CV..." : "Tạo CV tối ưu cho JD này"}
                                    </Button>
                                    <Button
                                        variant="secondary"
                                        onClick={handleDownloadDocx}
                                        disabled={isDownloadingDocx}
                                    >
                                        {isDownloadingDocx ? (
                                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                        ) : (
                                            <Download className="mr-2 h-4 w-4" />
                                        )}
                                        Tải CV (.docx)
                                    </Button>
                                </div>
                            </CardHeader>
                        </Card>

                        {tailoredCv && (
                            <>
                                <Card>
                                    <CardHeader>
                                        <CardTitle className="text-base">Tóm tắt hồ sơ đề xuất (Tailored Summary)</CardTitle>
                                    </CardHeader>
                                    <CardContent>
                                        <p className="text-sm leading-relaxed">{tailoredCv.tailored_summary}</p>
                                    </CardContent>
                                </Card>

                                <Card>
                                    <CardHeader>
                                        <CardTitle className="text-base">
                                            So sánh Before → After từng mục kinh nghiệm / dự án
                                        </CardTitle>
                                    </CardHeader>
                                    <CardContent className="space-y-4">
                                        {tailoredCv.rewritten_bullets.map((item, idx) => (
                                            <div key={idx} className="space-y-3 rounded-lg border bg-background p-4">
                                                <div className="grid gap-3 md:grid-cols-2">
                                                    <div className="rounded-md border border-muted bg-muted/30 p-3">
                                                        <div className="mb-1 text-xs font-semibold uppercase text-muted-foreground">
                                                            Before (CV gốc)
                                                        </div>
                                                        <p className="text-sm text-muted-foreground">{item.original_text}</p>
                                                    </div>
                                                    <div className="rounded-md border border-emerald-200 bg-emerald-50/40 p-3 dark:border-emerald-900 dark:bg-emerald-950/20">
                                                        <div className="mb-1 flex items-center gap-1 text-xs font-semibold uppercase text-emerald-700 dark:text-emerald-400">
                                                            <ArrowRight className="h-3.5 w-3.5" />
                                                            After (Đã tối ưu ATS)
                                                        </div>
                                                        <p className="text-sm leading-relaxed">
                                                            {highlightKeywords(item.improved_text, item.matched_keywords)}
                                                        </p>
                                                    </div>
                                                </div>
                                                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
                                                    <span>Lý do: {item.reason}</span>
                                                    <div className="flex flex-wrap gap-1.5">
                                                        {item.matched_keywords.map((kw) => (
                                                            <Badge key={kw} variant="secondary" className="text-xs">
                                                                +{kw}
                                                            </Badge>
                                                        ))}
                                                    </div>
                                                </div>
                                            </div>
                                        ))}
                                    </CardContent>
                                </Card>

                                {tailoredCv.ats_optimization_tips.length > 0 && (
                                    <Card>
                                        <CardHeader>
                                            <CardTitle className="text-base">Gợi ý tối ưu ATS bổ sung</CardTitle>
                                        </CardHeader>
                                        <CardContent>
                                            <ul className="list-inside list-disc space-y-1 text-sm text-muted-foreground">
                                                {tailoredCv.ats_optimization_tips.map((tip, idx) => (
                                                    <li key={idx}>{tip}</li>
                                                ))}
                                            </ul>
                                        </CardContent>
                                    </Card>
                                )}
                            </>
                        )}
                    </div>
                )}

                {activeTab === "gap" && (isStreaming || streamedText) && (
                    <Card className="border-primary/40 bg-primary/5">
                        <CardHeader>
                            <CardTitle className="flex items-center gap-2 text-base">
                                {isStreaming ? (
                                    <Loader2 className="h-4 w-4 animate-spin text-primary" />
                                ) : (
                                    <Sparkles className="h-4 w-4 text-primary" />
                                )}
                                {isStreaming ? "Gemini đang phân tích theo thời gian thực..." : "Kết quả Stream AI"}
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="whitespace-pre-wrap text-sm leading-relaxed">
                                {streamedText || "Đang khởi tạo luồng phân tích từ Gemini..."}
                                {isStreaming && <span className="ml-1 inline-block h-4 w-1.5 animate-pulse bg-primary align-middle" />}
                            </div>
                        </CardContent>
                    </Card>
                )}

                {activeTab === "gap" && latestReport && (
                    <>
                        <Card>
                            <CardHeader>
                                <div className="flex items-center justify-between">
                                    <CardTitle>Mức độ phù hợp tổng thể</CardTitle>
                                    <span className="text-3xl font-bold text-primary">{latestReport.match_score}%</span>
                                </div>
                                <Progress value={latestReport.match_score} className="h-3" />
                            </CardHeader>
                            <CardContent>
                                <p className="text-sm leading-relaxed">{latestReport.summary}</p>
                            </CardContent>
                        </Card>

                        <div className="grid gap-4 md:grid-cols-2">
                            <Card>
                                <CardHeader>
                                    <CardTitle className="flex items-center gap-2 text-base">
                                        <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                                        Kỹ năng đã đáp ứng ({latestReport.matched_skills.length})
                                    </CardTitle>
                                </CardHeader>
                                <CardContent className="flex flex-wrap gap-2">
                                    {latestReport.matched_skills.map((s) => (
                                        <Badge key={s} variant="secondary">
                                            {s}
                                        </Badge>
                                    ))}
                                </CardContent>
                            </Card>

                            <Card>
                                <CardHeader>
                                    <CardTitle className="flex items-center gap-2 text-base">
                                        <AlertTriangle className="h-5 w-5 text-amber-600" />
                                        Lỗ hổng kỹ năng cần bổ sung ({latestReport.missing_gaps.length})
                                    </CardTitle>
                                </CardHeader>
                                <CardContent className="flex flex-wrap gap-2">
                                    {latestReport.missing_gaps.map((s) => (
                                        <Badge key={s} variant="destructive">
                                            {s}
                                        </Badge>
                                    ))}
                                </CardContent>
                            </Card>
                        </div>

                        <Card>
                            <CardHeader>
                                <CardTitle>Lộ trình học tập & hành động đề xuất</CardTitle>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                {latestReport.study_roadmap.map((step) => (
                                    <div key={step.week} className="rounded-lg border bg-background p-4">
                                        <div className="mb-2 font-semibold">
                                            Tuần {step.week}: {step.topic}
                                        </div>
                                        <ul className="list-inside list-disc space-y-1 text-sm text-muted-foreground">
                                            {step.action_items.map((item, idx) => (
                                                <li key={idx}>{item}</li>
                                            ))}
                                        </ul>
                                    </div>
                                ))}
                            </CardContent>
                        </Card>
                    </>
                )}
            </main>
        </div>
    );
}

export default function JobDetailPage() {
    return (
        <Suspense
            fallback={
                <div className="min-h-screen bg-muted/20">
                    <Navbar />
                    <div className="mx-auto max-w-5xl p-6 text-sm text-muted-foreground">
                        Đang tải chi tiết công việc...
                    </div>
                </div>
            }
        >
            <JobDetailContent />
        </Suspense>
    );
}