
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

async function main() {
    try {
        const count = await prisma.amoEvent.count();
        console.log(`Total AmoEvents in DB: ${count}`);

        const recentEvents = await prisma.amoEvent.findMany({
            take: 5,
            orderBy: { dateCreated: 'desc' }
        });

        console.log('Recent 5 events:', JSON.stringify(recentEvents, null, 2));
    } catch (e) {
        console.error(e);
    } finally {
        await prisma.$disconnect();
    }
}

main();
