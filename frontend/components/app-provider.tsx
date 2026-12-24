"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { request, type Me } from "@/lib/api";
import { KeyDialog } from "./key-dialog";

type App = {
  me: Me | null | undefined; // undefined: not known yet
  questionsLeft: number | null;
  refresh: () => Promise<void>;
  toggleFavourite: (id: string) => Promise<void>;
  openKeyDialog: () => void;
};

const AppContext = createContext<App | null>(null);

export function useApp() {
  const app = useContext(AppContext);
  if (!app) throw new Error("useApp needs AppProvider");
  return app;
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>();
  const [questionsLeft, setQuestionsLeft] = useState<number | null>(null);
  const [keyOpen, setKeyOpen] = useState(false);

  const refresh = useCallback(async () => {
    const [user, usage] = await Promise.all([
      request<Me | null>("/me").catch(() => null),
      request<{ left: number }>("/questions-left").catch(() => null),
    ]);
    setMe(user);
    setQuestionsLeft(usage?.left ?? null);
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void refresh();
  }, [refresh]);

  const toggleFavourite = useCallback(
    async (id: string) => {
      if (!me) return;
      const on = !me.favourites.includes(id);
      const favourites = on ? [...me.favourites, id] : me.favourites.filter((f) => f !== id);
      setMe({ ...me, favourites }); // show it at once, and undo it if saving fails
      try {
        await request(`/favourites/${id}`, { method: on ? "PUT" : "DELETE" });
      } catch {
        setMe(me);
      }
    },
    [me],
  );

  const openKeyDialog = useCallback(() => setKeyOpen(true), []);
  const app = useMemo(
    () => ({ me, questionsLeft, refresh, toggleFavourite, openKeyDialog }),
    [me, questionsLeft, refresh, toggleFavourite, openKeyDialog],
  );

  return (
    <AppContext.Provider value={app}>
      {children}
      {keyOpen && <KeyDialog onClose={() => setKeyOpen(false)} />}
    </AppContext.Provider>
  );
}
