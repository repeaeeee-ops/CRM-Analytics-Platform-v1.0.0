'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    // Автоматически перенаправляем на страницу /all-data
    router.push('/all-data');
  }, [router]);

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="text-center">
        <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mx-auto mb-4"></div>
        <p className="text-gray-600 text-lg">Загрузка платформы...</p>
        <p className="text-gray-400 text-sm mt-2">Перенаправление на таблицу AmoCRM</p>
      </div>
    </div>
  );
}
