import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { Cron, CronExpression } from '@nestjs/schedule';
import { firstValueFrom } from 'rxjs';
import * as fs from 'fs/promises';
import * as path from 'path';

@Injectable()
export class AmoAuthService implements OnModuleInit {
    private readonly logger = new Logger(AmoAuthService.name);
    private readonly tokensPath = path.resolve(process.cwd(), 'tokens.json');

    // Hardcoded credentials as per user request to ensure they are used
    private readonly CLIENT_ID = '081eafcf-d64d-4a4c-b709-ab726e4fc1a7';
    private readonly CLIENT_SECRET = 'C7G0f2apZHbyYok5YTyqpN7xeC8QXmxJe03Wukp9DpTHN4Fdi3eurqrCYht05fxu';
    private readonly REDIRECT_URI = 'https://webhook.site/abd69d73-dc4b-4120-969e-5436b5f5401e';
    private readonly AUTH_URL = 'https://ibgpropertyhkt.amocrm.ru/oauth2/access_token';

    private accessToken: string | null = null;
    private refreshToken: string | null = null;
    private expiresAt: number = 0;

    constructor(
        private readonly httpService: HttpService,
        // ConfigService removed from constructor
    ) { }

    async onModuleInit() {
        await this.loadTokens();
    }

    private async loadTokens() {
        try {
            const data = await fs.readFile(this.tokensPath, 'utf-8');
            const tokens = JSON.parse(data);
            this.accessToken = tokens.access_token;
            this.refreshToken = tokens.refresh_token;
            this.expiresAt = tokens.expires_at || 0;
            this.logger.log('Tokens loaded successfully');
        } catch (error) {
            this.logger.error(`Failed to load tokens from ${this.tokensPath}`, error);
        }
    }

    private async saveTokens(accessToken: string, refreshToken: string, expiresIn: number) {
        try {
            const expiresAt = Math.floor(Date.now() / 1000) + expiresIn;
            const data = JSON.stringify({
                access_token: accessToken,
                refresh_token: refreshToken,
                expires_at: expiresAt,
            }, null, 2);

            await fs.writeFile(this.tokensPath, data);

            this.accessToken = accessToken;
            this.refreshToken = refreshToken;
            this.expiresAt = expiresAt;

            this.logger.log('Tokens saved successfully');
        } catch (error) {
            this.logger.error('Failed to save tokens', error);
        }
    }

    async getAccessToken(): Promise<string> {
        if (!this.accessToken || !this.refreshToken) {
            await this.loadTokens();
        }

        const now = Math.floor(Date.now() / 1000);
        // Refresh if expired or about to expire (e.g. within 5 minutes)
        if (!this.accessToken || now >= this.expiresAt - 300) {
            this.logger.log('Token expired or missing, refreshing...');
            await this.refreshTokens();
        }

        if (!this.accessToken) {
            throw new Error('No access token available even after refresh attempt');
        }

        return this.accessToken;
    }

    async refreshTokens() {
        if (!this.refreshToken) {
            this.logger.error('No refresh token available');
            throw new Error('No refresh token available');
        }

        try {
            this.logger.log('Refreshing AmoCRM access token...');
            const response = await firstValueFrom(
                this.httpService.post(this.AUTH_URL, {
                    client_id: this.CLIENT_ID,
                    client_secret: this.CLIENT_SECRET,
                    grant_type: 'refresh_token',
                    refresh_token: this.refreshToken,
                    redirect_uri: this.REDIRECT_URI,
                })
            );

            const { access_token, refresh_token, expires_in } = response.data;
            await this.saveTokens(access_token, refresh_token, expires_in);
            this.logger.log('Access token refreshed successfully');
        } catch (error) {
            this.logger.error('Failed to refresh token', error.response?.data || error.message);
            throw error;
        }
    }

    @Cron(CronExpression.EVERY_12_HOURS)
    async handleCron() {
        this.logger.log('Running scheduled token refresh');
        try {
            await this.refreshTokens();
        } catch (e) {
            this.logger.error('Scheduled refresh failed', e);
        }
    }
}