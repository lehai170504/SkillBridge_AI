"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { jobService } from "@/services/job.service";
import { interviewService } from "@/services/interview.service";
import { InterviewSession } from "@/types/api";
import { Navbar } from "@/components/layout/Navbar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";
import {
    ArrowLeft,
    Bot,
    CheckCircle2,
    Loader2,
    MessageSquare,
    Send,
    Sparkles,
    Trophy,
    User as UserIcon,
} from "lucide-react";

function InterviewRoomContent() {
    const params = useParams<{ id: string }>();
    const jobId = Number(params.id);

    const [session, setSession] = useState<InterviewSession | null>(null);
    const [answerInput, setAnswerInput] = useState("");

    const { data: job } = useQuery({
        queryKey: ["job", jobId],
        queryFn: () => jobService.getJob(jobId),
        enabled: !Number.isNaN(jobId),
    });

    const { data: existingSessions = [] } = useQuery({
        queryKey: ["job-interviews", jobId],
        queryFn: () => interviewService.listJobInterviews(jobId),
        enabled: !Number.isNaN(jobId),
    });

    useEffect(() => {
        if (!session && existingSessions.length > 0) {
            setSession(existingSessions[0]);
        }
    }, [existingSessions, session]);

    const startMutation = useMutation({
        mutationFn: () => interviewService.startInterview(jobId),
        onSuccess: (created) => {
            setSession(created);
            setAnswerInput("");
            toast.success("Phòng phỏng vấn AI đã sẵn sàng với 5 câu hỏi!");
        },
        onError: () => toast.error("Không thể khởi tạo phiên phỏng vấn."),
    });

    const answerMutation = useMutation({
        mutationFn: ({
            sessionId,
            answer,
            questionIndex,
        }: {
            sessionId: number;
            answer: string;
            questionIndex: number;
        }) => interviewService.submitAnswer(sessionId, answer, questionIndex),
        onSuccess: (updated) => {
            setSession(updated);
            setAnswerInput("");
            if (updated.status === "completed") {
                toast.success(`Hoàn tất phỏng vấn! Điểm tổng kết: ${updated.overall_score}/10`);
            } else {
                toast.success("AI đã chấm điểm câu trả lời của bạn!");
            }
        },
        onError: () => toast.error("Không thể gửi câu trả lời."),
    });

    const totalQuestions = session?.questions_json.length || 5;
    const answeredCount = session?.transcript_json.length || 0;
    const currentQuestion =
        session && session.status === "in_progress"
            ? session.questions_json.find(
                  (q) => !session.transcript_json.some((t) => t.question_index === q.index)
              )
            : null;

    const handleSendAnswer = () => {
        if (!session || !currentQuestion || !answerInput.trim()) return;
        answerMutation.mutate({
            sessionId: session.id,
            answer: answerInput.trim(),
            questionIndex: currentQuestion.index,
        });
    };

    return (
        <div className="min-h-screen bg-muted/20">
            <Navbar />
            <main className="mx-auto max-w-4xl space-y-6 p-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                    <Link
                        href={`/jobs/${jobId}`}
                        className="inline-flex items-center text-sm text-muted-foreground hover:text-foreground"
                    >
                        <ArrowLeft className="mr-1.5 h-4 w-4" />
                        Quay lại chi tiết JD
                    </Link>
                    <Button
                        variant={session ? "outline" : "default"}
                        onClick={() => startMutation.mutate()}
                        disabled={startMutation.isPending || Number.isNaN(jobId)}
                    >
                        {startMutation.isPending ? (
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        ) : (
                            <Sparkles className="mr-2 h-4 w-4" />
                        )}
                        {session ? "Bắt đầu phiên phỏng vấn mới" : "Bắt đầu phỏng vấn AI (5 câu)"}
                    </Button>
                </div>

                <Card>
                    <CardHeader>
                        <CardTitle className="flex items-center gap-2 text-xl">
                            <MessageSquare className="h-5 w-5 text-primary" />
                            Phòng Phỏng Vấn Kỹ Thuật AI — {job?.title || `Job #${jobId}`}
                        </CardTitle>
                        <CardDescription>
                            Gemini đóng vai Senior Technical Interviewer đặt câu hỏi xoáy vào các kỹ năng còn thiếu trong CV của bạn
                        </CardDescription>
                    </CardHeader>
                    {session && (
                        <CardContent className="space-y-2">
                            <div className="flex items-center justify-between text-xs text-muted-foreground">
                                <span>
                                    Tiến độ: {answeredCount}/{totalQuestions} câu hỏi
                                </span>
                                <Badge variant={session.status === "completed" ? "default" : "secondary"}>
                                    {session.status === "completed" ? "Đã hoàn thành" : "Đang phỏng vấn"}
                                </Badge>
                            </div>
                            <Progress value={(answeredCount / totalQuestions) * 100} className="h-2" />
                        </CardContent>
                    )}
                </Card>

                {session?.transcript_json.map((entry) => (
                    <Card key={entry.question_index} className="space-y-2">
                        <CardHeader className="pb-2">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex items-center gap-2">
                                    <Bot className="h-4 w-4 text-primary" />
                                    <span className="text-sm font-semibold">
                                        Câu {entry.question_index + 1}
                                    </span>
                                    <Badge variant="outline">{entry.skill}</Badge>
                                </div>
                                <Badge variant={entry.score >= 7 ? "default" : "secondary"}>
                                    Điểm: {entry.score}/10
                                </Badge>
                            </div>
                            <p className="pt-1 text-sm font-medium">{entry.question}</p>
                        </CardHeader>
                        <CardContent className="space-y-3 text-sm">
                            <div className="rounded-lg border bg-muted/40 p-3">
                                <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
                                    <UserIcon className="h-3.5 w-3.5" />
                                    Câu trả lời của bạn
                                </div>
                                <p className="whitespace-pre-wrap">{entry.answer}</p>
                            </div>

                            <div className="rounded-lg border border-primary/20 bg-primary/5 p-3 space-y-2">
                                <div className="font-semibold text-primary">Nhận xét từ AI Interviewer</div>
                                <p>{entry.feedback}</p>
                                {entry.missing_points.length > 0 && (
                                    <div>
                                        <span className="text-xs font-semibold uppercase text-amber-700 dark:text-amber-400">
                                            Điểm còn thiếu sót:
                                        </span>
                                        <ul className="mt-1 list-inside list-disc text-muted-foreground">
                                            {entry.missing_points.map((pt, i) => (
                                                <li key={i}>{pt}</li>
                                            ))}
                                        </ul>
                                    </div>
                                )}
                                <div className="rounded-md border bg-background p-2.5">
                                    <div className="mb-1 flex items-center gap-1 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
                                        <CheckCircle2 className="h-3.5 w-3.5" />
                                        Gợi ý trả lời mẫu chuẩn Senior
                                    </div>
                                    <p className="text-muted-foreground">{entry.senior_sample_answer}</p>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                ))}

                {currentQuestion && (
                    <Card className="border-primary/40">
                        <CardHeader>
                            <div className="flex items-center justify-between gap-2">
                                <CardTitle className="flex items-center gap-2 text-base">
                                    <Bot className="h-5 w-5 text-primary" />
                                    Câu hỏi {currentQuestion.index + 1}/{totalQuestions}
                                </CardTitle>
                                <div className="flex gap-2">
                                    <Badge variant="outline">{currentQuestion.skill}</Badge>
                                    <Badge variant="secondary">{currentQuestion.difficulty}</Badge>
                                </div>
                            </div>
                            <p className="pt-2 text-base font-medium leading-relaxed">
                                {currentQuestion.question}
                            </p>
                        </CardHeader>
                        <CardContent className="space-y-3">
                            <Textarea
                                rows={5}
                                placeholder="Nhập câu trả lời kỹ thuật của bạn (nêu rõ kiến trúc, trade-off, ví dụ thực tế)..."
                                value={answerInput}
                                onChange={(e) => setAnswerInput(e.target.value)}
                                disabled={answerMutation.isPending}
                            />
                            <div className="flex justify-end">
                                <Button
                                    onClick={handleSendAnswer}
                                    disabled={answerMutation.isPending || answerInput.trim().length < 2}
                                >
                                    {answerMutation.isPending ? (
                                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                    ) : (
                                        <Send className="mr-2 h-4 w-4" />
                                    )}
                                    {answerMutation.isPending ? "AI đang chấm điểm..." : "Gửi câu trả lời"}
                                </Button>
                            </div>
                        </CardContent>
                    </Card>
                )}

                {session?.status === "completed" && (
                    <Card className="border-emerald-300 bg-emerald-50/40 dark:border-emerald-900 dark:bg-emerald-950/20">
                        <CardHeader>
                            <CardTitle className="flex items-center gap-2 text-lg text-emerald-800 dark:text-emerald-300">
                                <Trophy className="h-5 w-5" />
                                Tổng kết buổi phỏng vấn — {session.overall_score}/10 điểm
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <p className="text-sm leading-relaxed">{session.feedback}</p>
                        </CardContent>
                    </Card>
                )}
            </main>
        </div>
    );
}

export default function InterviewPage() {
    return (
        <Suspense
            fallback={
                <div className="min-h-screen bg-muted/20">
                    <Navbar />
                    <div className="mx-auto max-w-4xl p-6 text-sm text-muted-foreground">
                        Đang tải phòng phỏng vấn AI...
                    </div>
                </div>
            }
        >
            <InterviewRoomContent />
        </Suspense>
    );
}
