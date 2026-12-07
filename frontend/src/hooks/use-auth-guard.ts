"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

export function useAuthGuard() {
    const router = useRouter();
    const [authorized, setAuthorized] = useState(false);

    useEffect(() => {
        const token = localStorage.getItem("skillbridge_token");
        if (!token) {
            router.replace("/login");
            return;
        }
        setAuthorized(true);
    }, [router]);

    return authorized;
}