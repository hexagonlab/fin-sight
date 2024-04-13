'use client'

import { createClient } from "@/utils/supabase/client";
import { redirect } from "next/navigation";
import StatementForm from "./_components/form";
import Analytic from "./_components/analytic";
import { useEffect, useState } from "react";
import { Statement } from "./validations";

export default function ProtectedPage() {
  const supabase = createClient();
  const [statementData, setStatementData] = useState<Statement[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    supabase.auth.getUser().then(({ data: { user } }) => {
      if (!user) {
        return redirect("/login");
      }
    })

  }, [])


  return (
    <div className="animate-in flex-1 flex flex-col gap-8 w-full px-4">
      <h2 className="font-bold text-4xl mb-4">Statement analyzer</h2>
      <div className="flex gap-6 items-start flex-1">
        <StatementForm callback={setStatementData} loading={loading} setLoading={setLoading} />
        <Analytic data={statementData} loading={loading} />
      </div>
    </div>
  );
}
