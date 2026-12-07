"use client";

import { Suspense } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { jobService } from "@/services/job.service";
import { analysisService } from "@/services/analysis.service";
import { Navbar } from "@/components/layout/Navbar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";
import { CheckCircle2, AlertTriangle, Sparkles } from "lucide-react";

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

    const analyzeMutation = useMutation({
        mutationFn: () => analysisService.runAnalysis(jobId),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["job-analyses", jobId] });
            toast.success("Gemini đã hoàn tất phân tích CV vs JD!");
        },
        onError: () => toast.error("Không thể chạy phân tích AI."),
    });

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
                        <Button onClick={() => analyzeMutation.mutate()} disabled={analyzeMutation.isPending}>
                            <Sparkles className="mr-2 h-4 w-4" />
                            {analyzeMutation.isPending ? "Gemini đang phân tích..." : "Chạy phân tích AI mới"}
                        </Button>
                    </CardHeader>
                    <CardContent>
                        <p className="whitespace-pre-line text-sm text-muted-foreground">{job?.raw_content}</p>
                    </CardContent>
                </Card>

                {latestReport && (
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