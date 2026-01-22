import { Component, OnDestroy, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TitleService } from '../../shared/Services/title.service';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { ListService } from '../../services/list.service';

@Component({
  selector: 'app-device-type-details',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './device-type-details.component.html',
  styleUrl: './device-type-details.component.scss'
})
export class DeviceTypeDetailsComponent implements OnInit, OnDestroy {

  private subscriptions = new Subscription();
  loading = false;

  deviceType: any = null;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private titleService: TitleService,
    private listService: ListService
  ) { }

  ngOnInit(): void {
    const id = this.route.snapshot.paramMap.get('device_type');

    if (!id) {
      console.error("No device type provided in route.");
      this.router.navigate(['/']); // fallback navigation
      return;
    }

    this.fetchDeviceTypeDetails(id);
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  /** Fetch Device Type Details */
  fetchDeviceTypeDetails(id: string): void {
    this.loading = true;

    try {
      const sub = this.listService.getDetails('device_types', id).subscribe({
        next: (res: any) => {
          try {
            const data = res?.data;
            this.deviceType = this.mapDeviceTypeDetails(data);

            if (this.deviceType?.type_name) {
              this.titleService.updateTitle(`Device Type: ${this.deviceType.type_name}`);
            }
          } catch (innerErr) {
            console.error("Error mapping device type details:", innerErr);
          }
        },
        error: (err: any) => {
          console.error("Device type fetch failed:", err);
        },
        complete: () => {
          this.loading = false; // ALWAYS RUNS (acts like finally)
        }
      });

      this.subscriptions.add(sub);

    } catch (outerErr) {
      console.error("Unexpected error in fetchDeviceTypeDetails:", outerErr);
      this.loading = false;
    }
  }

  /** Map device type fields similar to device details mapping style */
  private mapDeviceTypeDetails(data: any) {
    if (!data) return null;

    const formatDate = (date: any) => {
      if (!date) return null;
      if (typeof date === 'string') return date.split('T')[0];
      return date;
    };

    return {
      id: data.id,
      type_name: data.name,
      description: data.description ?? null,

      manufacturer: data.make?.name ?? null,

      height_u: data.height ?? data.model?.height ?? null,

      total_models: data.stats?.model_count ?? 0,
      total_devices: data.stats?.device_count ?? 0,

      created_date: formatDate(data.created_at),
      last_updated: formatDate(data.last_updated),

      // In case you want future expansion for listing related models/devices
      models: data.models ?? [],
      device_types: data.device_types ?? []
    };
  }
}
