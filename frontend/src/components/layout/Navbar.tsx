"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { authService } from "@/services/auth.service";
import { Button } from "@/components/ui/button";
import { Briefcase, FileUser, LogOut, Sparkles } from "lucide-react";

function NavbarInner() {
    const pathname = usePathname();
    const router = useRouter();

    const handleLogout = () => {
        authService.logout();
        router.push("/login");
    };

    return (
        <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur">
            <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4">
                <div className="flex items-center gap-6">
                    <Link href="/jobs" className="flex items-center gap-2 font-semibold">
                        <Sparkles className="h-5 w-5 text-primary" />
                        <span>SkillBridge AI</span>
                    </Link>
                    <nav className="flex items-center gap-1">
                        <Link href="/jobs">
                            <Button variant={pathname.startsWith("/jobs") ? "secondary" : "ghost"} size="sm">
                                <Briefcase className="mr-2 h-4 w-4" />
                                Danh sách JD
                            </Button>
                        </Link>
                        <Link href="/profile">
                            <Button variant={pathname === "/profile" ? "secondary" : "ghost"} size="sm">
                                <FileUser className="mr-2 h-4 w-4" />
                                Hồ sơ & CV PDF
                            </Button>
                        </Link>
                    </nav>
                </div>
                <Button variant="outline" size="sm" onClick={handleLogout}>
                    <LogOut className="mr-2 h-4 w-4" />
                    Đăng xuất
                </Button>
            </div>
        </header>
    );
}

export function Navbar() {
    return (
        <Suspense
            fallback={
                <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur">
                    <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4">
                        <div className="flex items-center gap-2 font-semibold">
                            <Sparkles className="h-5 w-5 text-primary" />
                            <span>SkillBridge AI</span>
                        </div>
                    </div>
                </header>
            }
        >
            <NavbarInner />
        </Suspense>
    );
}