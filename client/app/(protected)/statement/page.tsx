import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import { getStatements } from "./actions/statement";
import { stsColumns } from "./_components/statements-columns";
import { DataTable } from "@/components/ui/data-table/data-table";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default async function ProtectedPage() {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  const { data: statements, error } = await getStatements();

  return (
    <Card className="rounded-3xl mt-9">
      <CardHeader>
        <CardTitle className="text-3xl">Тайлангууд</CardTitle>
      </CardHeader>
      <CardContent>
        <DataTable columns={stsColumns} data={statements} />
      </CardContent>
    </Card>
  );
}
