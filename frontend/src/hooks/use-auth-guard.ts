"use client";

import { useEffect, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";

const emptySubscribe = () => () => {};

export function useAuthGuard() {
    const router = useRouter();
    const authorized = useSyncExternalStore(
        emptySubscribe,
        () => Boolean(localStorage.getItem("skillbridge_token")),
        () => false
    );

    useEffect(() => {
        if (!localStorage.getItem("skillbridge_token")) {
            router.replace("/login");
        }
    }, [router]);

    return authorized;
}
