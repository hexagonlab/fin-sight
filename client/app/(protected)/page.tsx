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
    <div className="animate-in flex-1 flex flex-col gap-20 max-w-4xl px-3">
      <main className="flex-1 flex flex-col gap-6">
        <h2 className="font-bold text-4xl mb-4">Тавтай морил!</h2>

        <div>
          <h3 className="font-bold text-2xl my-4">FIN-SIGHT гэж юу вэ?</h3>
          <p>
            FIN-SIGHT бол санхүүгийн тайлангаа илүү сайн ойлгоход тань туслах банкны хуулганы анализ хийдэг систем юм.
          </p>
          <h3 className="font-bold text-2xl my-4">Дансны хуулга анализ хийх</h3>
          <p>
            <Link href="/statement/create" className=" underline font-bold text-blue-500">Энд</Link> дарж банкны хуулгаа анализ хийх боломжтой.
          </p>

        </div>
      </main>
    </div>
  );
}
