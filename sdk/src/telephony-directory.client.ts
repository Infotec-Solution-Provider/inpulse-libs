import axios from "axios";
import {
	crmMutationConfig,
	type CrmRequestContext,
} from "./crm-request-context";
export interface TelephonyExtension {
	id: number;
	name: string;
	extension: string;
	version: number;
}
export interface TelephonyTransferOption {
	key: string;
	name: string;
	extension: string;
	source: "operator" | "directory";
}
/** Directory access captures the session and never refreshes/replays a mutation. */
export default class TelephonyDirectoryClient {
	private readonly http;
	private readonly context: Readonly<CrmRequestContext>;
	constructor(baseUrl: string, context: CrmRequestContext) {
		this.http = axios.create({
			baseURL: baseUrl,
			timeout: 45000,
			maxRedirects: 0,
		});
		this.context = Object.freeze({ ...context });
	}
	async options() {
		return (
			await this.http.get<{ data: TelephonyTransferOption[] }>(
				"/api/telephony/transfer-options",
				crmMutationConfig(this.context),
			)
		).data.data;
	}
	async list() {
		return (
			await this.http.get<{ data: TelephonyExtension[] }>(
				"/api/telephony/extensions",
				crmMutationConfig(this.context),
			)
		).data.data;
	}
	async create(value: { name: string; extension: string }) {
		return (
			await this.http.post<{ data: TelephonyExtension }>(
				"/api/telephony/extensions",
				value,
				crmMutationConfig(this.context),
			)
		).data.data;
	}
	async update(
		id: number,
		value: { name: string; extension: string; version: number },
	) {
		return (
			await this.http.patch<{ data: TelephonyExtension }>(
				`/api/telephony/extensions/${id}`,
				value,
				crmMutationConfig(this.context),
			)
		).data.data;
	}
	async remove(id: number, version: number) {
		await this.http.delete(`/api/telephony/extensions/${id}`, {
			...crmMutationConfig(this.context),
			data: { version },
		});
	}
}
