import { Module } from '@nestjs/common';
import { AmoService } from './amo.service';
import { AmoAuthService } from './amo-auth.service';
import { HttpModule } from '@nestjs/axios';

@Module({
    imports: [HttpModule],
    providers: [AmoService, AmoAuthService],
    exports: [AmoService, AmoAuthService],
})
export class AmoModule { }