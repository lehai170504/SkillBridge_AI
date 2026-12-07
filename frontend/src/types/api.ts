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