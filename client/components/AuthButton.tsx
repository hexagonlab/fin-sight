import { createClient } from "@/utils/supabase/server";
import Link from "next/link";
import { redirect } from "next/navigation";

export default async function AuthButton() {
  const supabase = createClient();

  const {
    data: { user },
  } = await supabase.auth.getUser();

  const signOut = async () => {
    "use server";

    const supabase = createClient();
    await supabase.auth.signOut();
    return redirect("/login");
  };

  return user ? (
    <div className="flex items-center gap-4">
      Сайн уу, {user.email}!
      <form action={signOut}>
        <button className="py-2 px-4 rounded-md no-underline border border-foreground text-background bg-foreground hover:bg-background hover:text-foreground">
          Гарах
        </button>
      </form>
    </div>
  ) : (
    <Link
      href="/login"
      className="py-2 px-3 flex rounded-md no-underline"
    >
      Нэвтрэх
    </Link>
  );
}
