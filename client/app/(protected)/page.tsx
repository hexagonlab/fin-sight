import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { createClient } from "@/utils/supabase/server";
import Link from "next/link";
import { redirect } from "next/navigation";

export default async function Index() {
  const supabase = createClient();

  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  return (
    <Card className=" mt-9 rounded-3xl">
      <CardHeader>
        <CardTitle className="text-3xl">
          Тавтай морил!
        </CardTitle>
      </CardHeader>
      <CardContent className="max-w-5xl">
        <div>
          <h3 className="font-bold text-2xl my-4">FIN-SIGHT гэж юу вэ?</h3>
          <p className="text-sm">
            FIN-SIGHT бол санхүүгийн тайлангаа илүү сайн ойлгоход тань туслах банкны хуулганы анализ хийдэг систем юм.
          </p>
          <h3 className="font-bold text-2xl my-4">Дансны хуулга анализ хийх</h3>
          <p className="text-sm">
            <Link href="/statement/create" className=" underline font-bold text-blue-500">Энд</Link> дарж банкны хуулгаа анализ хийх боломжтой.
          </p>

        </div>
      </CardContent>
    </Card>
  );
}
