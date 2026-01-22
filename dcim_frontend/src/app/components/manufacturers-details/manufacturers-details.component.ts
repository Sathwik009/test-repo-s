import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TitleService } from '../../shared/Services/title.service';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { ListService } from '../../services/list.service';

@Component({
  selector: 'app-manufacturers-details',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './manufacturers-details.component.html',
  styleUrls: ['./manufacturers-details.component.scss']
})
export class ManufacturersDetailsComponent implements OnInit, OnDestroy {

  private subscriptions = new Subscription();
  loading = false;

  make: any = null;

  constructor(
    private titleService: TitleService,
    private route: ActivatedRoute,
    private router: Router,
    private listService: ListService
  ) { }

  ngOnInit(): void {
    const makeName = this.route.snapshot.paramMap.get('manufacturerName');

    if (!makeName) {
      console.error("No manufacturer name found in route.");
      this.router.navigate(['/']);
      return;
    }

    this.fetchMakeDetails(makeName);
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  /** Fetch manufacturer details */
  fetchMakeDetails(name: string): void {
    this.loading = true;

    try {
      const sub = this.listService.getDetails('makes', name).subscribe({
        next: (res: any) => {
          try {
            const data = res?.data;
            this.make = this.mapManufacturerDetails(data);

            if (this.make?.name) {
              this.titleService.updateTitle(`Manufacturer: ${this.make.name}`);
            }
          } catch (innerErr) {
            console.error("Error mapping manufacturer details:", innerErr);
          }
        },
        error: (err: any) => {
          console.error("API error while fetching manufacturer details:", err);
        },
        complete: () => {
          this.loading = false; // FINALLY
        }
      });

      this.subscriptions.add(sub);

    } catch (outerErr) {
      console.error("Unexpected error in fetchMakeDetails:", outerErr);
      this.loading = false;
    }
  }

  /** Map API response into a clean UI-friendly structure */
  private mapManufacturerDetails(data: any) {
    if (!data) return null;

    return {
      name: data.name,
      description: data.description ?? null,

      // Stats
      total_models: data.stats?.total_models ?? 0,
      total_device_types: data.stats?.total_device_types ?? 0,
      total_racks: data.stats?.total_racks ?? 0,

      // Relations
      models: data.models ?? [],
      device_types: data.device_types ?? []
    };
  }
}
