export interface TokenResponse {
    access_token: string;
    token_type: string;
}

export interface UserProfile {
    id: number;
    user_id: number;
    full_name: string | null;
    target_role: string | null;
    experience_years: number;
    skills: string[];
    cv_raw_text: string | null;
}

export interface JobDescription {
    id: number;
    title: string;
    company: string | null;
    raw_content: string;
    extracted_skills: string[];
    created_at: string;
}

export interface RoadmapStep {
    week: number;
    topic: string;
    action_items: string[];
}

export interface AnalysisReport {
    id: number;
    job_id: number;
    match_score: number;
    summary: string;
    matched_skills: string[];
    missing_gaps: string[];
    study_roadmap: RoadmapStep[];
    created_at: string;
}

export interface TailoredBulletItem {
    original_text: string;
    improved_text: string;
    reason: string;
    matched_keywords: string[];
}

export interface TailoredCVResponse {
    tailored_summary: string;
    rewritten_bullets: TailoredBulletItem[];
    ats_optimization_tips: string[];
}

export interface InterviewQuestion {
    index: number;
    skill: string;
    question: string;
    difficulty: string;
}

export interface InterviewTranscriptEntry {
    question_index: number;
    skill: string;
    question: string;
    answer: string;
    score: number;
    missing_points: string[];
    senior_sample_answer: string;
    feedback: string;
}

export interface InterviewSession {
    id: number;
    user_id: number;
    job_id: number;
    questions_json: InterviewQuestion[];
    transcript_json: InterviewTranscriptEntry[];
    overall_score: number | null;
    feedback: string | null;
    status: "in_progress" | "completed";
    created_at: string;
}